import { apiClient } from '../../lib/api'

type Source = { label: string; url: string }
type PlaceRef = { slug: string; name: string }

export type Permit = {
  slug: string
  name: string
  kind: 'park' | 'conservation' | 'trekking' | 'local' | 'restricted' | 'heritage'
  kind_label: string
  summary: string
  where: string
  fees: { who: string; amount: string }[]
  fee_note: string
  rules: string[]
  destinations: PlaceRef[]
  sources: Source[]
}

export type GuideRule = { text: string; exception: string; sources: Source[] }

export type MonthInfo = { month: number; popular: boolean; monsoon: boolean; dry_in_monsoon: boolean }

export type DestinationTravelInfo = {
  destination: PlaceRef
  checked: string
  notice: string
  permits: Permit[]
  guide_rule: GuideRule | null
  season: {
    best_time: string
    months: MonthInfo[]
    note: string
    climate: {
      summer_max: number
      summer_min: number
      summer_rain: number
      winter_max: number
      winter_min: number
      winter_rain: number
    } | null
    sources: Source[]
  }
}

export type TravelOverview = {
  checked: string
  notice: string
  permits: Permit[]
  guide_rule: GuideRule
  seasons: { name: string; months: number[]; description: string }[]
  season_intro: string
  season_sources: Source[]
}

export const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

export const KIND_ICON: Record<Permit['kind'], string> = {
  park: '🌳',
  conservation: '🏔️',
  trekking: '🥾',
  local: '🏘️',
  restricted: '🛂',
  heritage: '🛕',
}

export function formatChecked(iso: string) {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' })
}

export async function getTravelOverview() {
  const response = await apiClient.get('/travel-info')
  return response.data as TravelOverview
}

export async function getDestinationTravelInfo(slug: string) {
  const response = await apiClient.get(`/travel-info/destinations/${encodeURIComponent(slug)}`)
  return response.data as DestinationTravelInfo
}

export async function listPermitsFor(destinations: string[]) {
  const params = new URLSearchParams()
  destinations.forEach((slug) => params.append('destination', slug))
  const response = await apiClient.get(`/travel-info/permits?${params.toString()}`)
  return response.data as Permit[]
}

// ---------- safety ----------

export type Phone = { label: string; number: string; tel: string; note: string }

export type SafetySection = {
  slug: string
  title: string
  points: string[]
  warning_title: string
  warnings: string[]
  sources: Source[]
}

export type SafetyOverview = {
  checked: string
  notice: string
  emergency_numbers: Phone[]
  emergency_sources: Source[]
  tourist_police_office: Phone
  rescue_office: Phone
  sections: SafetySection[]
}

export type LocalSafety = {
  destination: PlaceRef
  tourist_police: { place: string; phone: Phone | null; temporary: boolean }[]
  high_altitude: boolean
  high_altitude_note: string
  aid_post: { name: string; altitude_m: number; note: string } | null
  note: string
  sources: Source[]
}

export async function getSafety() {
  return (await apiClient.get('/travel-info/safety')).data as SafetyOverview
}

export async function getLocalSafety(destinations: string[]) {
  const params = new URLSearchParams()
  destinations.forEach((slug) => params.append('destination', slug))
  return (await apiClient.get('/travel-info/safety/places', { params })).data as LocalSafety[]
}
