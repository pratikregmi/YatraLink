import { apiClient } from '../../lib/api'
import type { Guide } from '../explore/api'

export type ExperienceCategory = 'cooking' | 'craft' | 'walk' | 'nature' | 'spiritual' | 'adventure' | 'other'
export type ExperienceStatus = 'pending' | 'approved' | 'rejected'
export type ExperienceBookingStatus = 'requested' | 'accepted' | 'declined' | 'cancelled' | 'completed'

type PlaceRef = { slug: string; name: string }
export type ExperienceGuide = { provider_id: number; name: string; languages: string[] }

export type Experience = {
  id: number
  category: ExperienceCategory
  category_label: string
  title: string
  summary: string
  description: string
  destination: PlaceRef
  meeting_point: string
  duration_minutes: number
  price_per_person: string
  currency: 'NPR'
  max_group: number
  /** Days of the week it runs, Monday = 0. */
  weekdays: number[]
  start_time: string | null
  includes: string | null
  guide: ExperienceGuide
  /** From approved verification records only. */
  trust_level: Guide['trust_level']
}

export type MyExperience = Experience & {
  status: ExperienceStatus
  review_note: string | null
  submitted_at: string | null
  reviewed_at: string | null
  is_active: boolean
  hidden_by_admin: boolean
  is_public: boolean
}

export type AdminExperience = MyExperience & {
  guide_email: string
  guide_status: string
  created_at: string | null
}

export type ExperienceInput = {
  category: ExperienceCategory
  title: string
  summary: string
  description: string
  destination_slug: string
  meeting_point: string
  duration_minutes: number
  price_per_person: string
  max_group: number
  weekdays: number[]
  start_time: string | null
  includes: string | null
}

export type ExperienceBooking = {
  id: number
  status: ExperienceBookingStatus
  day: string
  people: number
  price_snapshot: string
  currency: 'NPR'
  notes: string | null
  experience: {
    id: number
    title: string
    category_label: string
    destination: PlaceRef
    meeting_point: string
    start_time: string | null
    duration_minutes: number
  }
  guide: ExperienceGuide
  tourist_name: string
  created_at: string | null
}

export type DayPlaces = { day: string; runs: boolean; places_left: number }

export const CATEGORY_LABEL: Record<ExperienceCategory, string> = {
  cooking: 'Cooking and food',
  craft: 'Craft workshop',
  walk: 'Walk and heritage',
  nature: 'Nature',
  spiritual: 'Spiritual and wellbeing',
  adventure: 'Adventure',
  other: 'Other',
}

export const CATEGORY_MARK: Record<ExperienceCategory, string> = {
  cooking: '🥟',
  craft: '🏺',
  walk: '🛕',
  nature: '🌿',
  spiritual: '🪷',
  adventure: '🧗',
  other: '✳️',
}

export const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
export const WEEKDAY_NAMES = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

export const BOOKING_STATUS_LABEL: Record<ExperienceBookingStatus, string> = {
  requested: 'Waiting for the guide',
  accepted: 'Confirmed',
  declined: 'Declined',
  cancelled: 'Cancelled',
  completed: 'Done',
}

export function formatDuration(minutes: number) {
  const hours = Math.floor(minutes / 60)
  const rest = minutes % 60
  if (!hours) return `${rest} min`
  return rest ? `${hours} h ${rest} min` : `${hours} ${hours === 1 ? 'hour' : 'hours'}`
}

/** "Mon, Wed, Fri", or "Every day". */
export function describeWeekdays(days: number[]) {
  if (days.length === 7) return 'Every day'
  if (days.length === 5 && [0, 1, 2, 3, 4].every((day) => days.includes(day))) return 'Weekdays'
  if (days.length === 2 && days.includes(5) && days.includes(6)) return 'Weekends'
  return days.map((day) => WEEKDAYS[day]).join(', ')
}

/** Monday = 0, to match the backend. */
export function weekdayOf(isoDay: string) {
  const [year, month, day] = isoDay.split('-').map(Number)
  return (new Date(Date.UTC(year, month - 1, day)).getUTCDay() + 6) % 7
}

export function localIsoDay(offsetDays = 0) {
  const date = new Date()
  date.setDate(date.getDate() + offsetDays)
  const pad = (value: number) => String(value).padStart(2, '0')
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

/** The next days (up to `count`) this experience runs, starting tomorrow. */
export function nextRunDays(days: number[], count = 6) {
  const found: string[] = []
  for (let offset = 1; offset <= 60 && found.length < count; offset++) {
    const iso = localIsoDay(offset)
    if (days.includes(weekdayOf(iso))) found.push(iso)
  }
  return found
}

// ---------- public ----------

export async function listExperiences(params: { destination?: string; category?: ExperienceCategory | '' }) {
  const query: Record<string, string> = {}
  if (params.destination) query.destination = params.destination
  if (params.category) query.category = params.category
  return (await apiClient.get('/experiences', { params: query })).data as Experience[]
}

export async function getExperience(id: number) {
  return (await apiClient.get(`/experiences/${id}`)).data as Experience
}

export async function getPlaces(id: number, day: string) {
  return (await apiClient.get(`/experiences/${id}/places`, { params: { day } })).data as DayPlaces
}

// ---------- guide ----------

export async function listMyExperiences() {
  return (await apiClient.get('/experiences/mine')).data as MyExperience[]
}

export async function addExperience(input: ExperienceInput) {
  return (await apiClient.post('/experiences/mine', input)).data as MyExperience
}

export async function updateExperience(id: number, input: ExperienceInput) {
  return (await apiClient.put(`/experiences/mine/${id}`, input)).data as MyExperience
}

export async function setExperienceActive(id: number, isActive: boolean) {
  return (await apiClient.patch(`/experiences/mine/${id}/active`, { is_active: isActive })).data as MyExperience
}

// ---------- bookings ----------

export async function requestExperience(input: { experience_id: number; day: string; people: number; notes: string | null }) {
  return (await apiClient.post('/experiences/bookings', input)).data as ExperienceBooking
}

export async function listExperienceBookings() {
  return (await apiClient.get('/experiences/bookings')).data as ExperienceBooking[]
}

export async function setExperienceBookingStatus(id: number, status: ExperienceBookingStatus) {
  return (await apiClient.patch(`/experiences/bookings/${id}/status`, { status })).data as ExperienceBooking
}

// ---------- admin ----------

export async function listAdminExperiences() {
  return (await apiClient.get('/admin/experiences')).data as AdminExperience[]
}

export async function listExperiencesForReview() {
  return (await apiClient.get('/admin/experiences/review')).data as AdminExperience[]
}

export async function reviewExperience(id: number, decision: 'approve' | 'reject', note: string | null) {
  return (await apiClient.post(`/admin/experiences/${id}/review`, { decision, note })).data as AdminExperience
}

export async function setExperienceHidden(id: number, hidden: boolean) {
  return (await apiClient.patch(`/admin/experiences/${id}/visibility`, { hidden })).data as AdminExperience
}
