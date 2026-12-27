import { apiClient, type ProviderCategory } from '../../lib/api'

/** `point`: the pin is the place itself. `area`: a reference point inside a town, park or trek. */
export type MapLocation = {
  lat: number
  lng: number
  precision: 'point' | 'area'
}

export type Place = {
  slug: string
  name: string
  kind: string
  description: string
  location?: MapLocation | null
  /** Name search scoped to Nepal, e.g. "Poon Hill, Gandaki Province, Nepal". */
  maps_query: string
}

export type DestinationSummary = {
  slug: string
  name: string
  region: string
  kind: string
  tagline: string
  tags: string[]
  place_count: number
  /** How many stays the stays guide lists for this destination. */
  stay_count: number
  matched_places: Place[]
}

export type Highlight = {
  title: string
  kind: 'views' | 'culture' | 'festival' | 'food' | 'walk' | 'hike' | 'wildlife' | 'adventure' | 'crafts'
  when: string
  description: string
  place_slug: string
}

export type Dish = {
  slug: string
  name: string
  local_name: string
  category: string
  category_label: string
  diet: 'veg' | 'meat' | 'both'
  description: string
  where_note: string
  occasion: string
  /** Key into the credited photo set, or empty. */
  photo: string
  destinations: { slug: string; name: string }[]
}

export type FoodGuide = {
  categories: { key: string; label: string; count: number }[]
  dishes: Dish[]
}

export type RouteStage = {
  name: string
  note: string
  altitude_m: number | null
  /** True when sources only agree roughly, so the UI says "about". */
  approximate: boolean
  place_slug: string
  destination: string
  side_trip: boolean
  /** False for points passed during a day (a lake, a pass), not overnight stops. */
  sleep: boolean
}

export type SourceLink = { label: string; url: string; date: string }

export type TrekRoute = {
  slug: string
  name: string
  summary: string
  destinations: { slug: string; name: string }[]
  stages: RouteStage[]
  notes: { title: string; text: string; sources: SourceLink[] }[]
}

export type DestinationDetail = {
  slug: string
  name: string
  region: string
  kind: string
  tagline: string
  summary: string
  best_time: string
  getting_there: string
  tags: string[]
  suggested_services: ProviderCategory[]
  places: Place[]
  location: MapLocation | null
  map_zoom: number | null
  maps_query: string
  highlights: Highlight[]
  dishes: Dish[]
  routes: TrekRoute[]
  stay_count: number
}

export type TrustLevel = 'unverified' | 'basic' | 'medium' | 'high'

export type Guide = {
  id: number
  user_id: number
  full_name: string
  category: ProviderCategory
  bio: string
  years_experience: number
  daily_rate: string | null
  languages: string[]
  region: string | null
  destinations: string[]
  status: string
  trust_level: TrustLevel
  review_count: number
  average_rating: number | null
}

export type GuideReview = {
  id: number
  booking_id: number
  rating: number
  comment: string | null
  created_at: string
}

export type BookingStatus = 'requested' | 'accepted' | 'declined' | 'cancelled' | 'completed'

export type Booking = {
  id: number
  tourist_id: number
  provider_id: number
  provider_name: string
  tourist_name: string
  provider_category: ProviderCategory | null
  status: BookingStatus
  start_date: string
  end_date: string
  price_snapshot: string
  notes: string | null
  has_review: boolean
  created_at: string | null
}

export async function listDestinations(query?: string) {
  const response = await apiClient.get('/explore/destinations', {
    params: query?.trim() ? { q: query.trim() } : undefined,
  })
  return response.data as DestinationSummary[]
}

export async function getDestination(slug: string) {
  const response = await apiClient.get(`/explore/destinations/${encodeURIComponent(slug)}`)
  return response.data as DestinationDetail
}

export async function getFoodGuide(filters: { category?: string; destination?: string } = {}) {
  const response = await apiClient.get('/explore/food', {
    params: {
      ...(filters.category ? { category: filters.category } : {}),
      ...(filters.destination ? { destination: filters.destination } : {}),
    },
  })
  return response.data as FoodGuide
}

export async function listLanguages() {
  const response = await apiClient.get('/explore/languages')
  return response.data as string[]
}

export async function listGuides(filters: {
  destination?: string
  language?: string
  category?: ProviderCategory
  availableFrom?: string
  availableTo?: string
}) {
  const params: Record<string, string> = {}
  if (filters.availableFrom && filters.availableTo) {
    params.available_from = filters.availableFrom
    params.available_to = filters.availableTo
  }
  if (filters.destination) params.destination = filters.destination
  if (filters.language) params.language = filters.language
  if (filters.category) params.category = filters.category
  const response = await apiClient.get('/providers', { params })
  return response.data as Guide[]
}

export async function getGuide(id: number) {
  const response = await apiClient.get(`/providers/${id}`)
  return response.data as Guide
}

/** Days a guide can't take a new booking (blocked or already booked). Dates only. */
export async function getBusyDays(id: number, start: string, end: string) {
  const response = await apiClient.get(`/providers/${id}/busy-days`, { params: { start, end } })
  return (response.data as { days: string[] }).days
}

export async function getGuideReviews(id: number) {
  const response = await apiClient.get(`/providers/${id}/reviews`)
  return response.data as { reviews: GuideReview[]; average_rating: number | null }
}

/** Dates are whole days (YYYY-MM-DD). The last day is included in the booking. */
export async function requestBooking(payload: {
  provider_id: number
  first_day: string
  last_day: string
  notes?: string
}) {
  const response = await apiClient.post('/bookings', {
    provider_id: payload.provider_id,
    start_date: `${payload.first_day}T00:00:00Z`,
    end_date: `${addDays(payload.last_day, 1)}T00:00:00Z`,
    notes: payload.notes?.trim() || null,
  })
  return response.data as Booking
}

export async function listMyBookings() {
  const response = await apiClient.get('/bookings')
  return response.data as Booking[]
}

export async function cancelBooking(id: number) {
  const response = await apiClient.patch(`/bookings/${id}/status`, { status: 'cancelled' })
  return response.data as Booking
}

export async function reviewBooking(payload: {
  provider_id: number
  booking_id: number
  rating: number
  comment?: string
}) {
  const response = await apiClient.post(`/providers/${payload.provider_id}/reviews`, {
    booking_id: payload.booking_id,
    rating: payload.rating,
    comment: payload.comment?.trim() || null,
  })
  return response.data as GuideReview
}

export function addDays(isoDay: string, days: number) {
  const date = new Date(`${isoDay}T00:00:00Z`)
  date.setUTCDate(date.getUTCDate() + days)
  return date.toISOString().slice(0, 10)
}

export function dayCount(firstDay: string, lastDay: string) {
  const start = Date.parse(`${firstDay}T00:00:00Z`)
  const end = Date.parse(`${lastDay}T00:00:00Z`)
  return Math.round((end - start) / 86_400_000) + 1
}
