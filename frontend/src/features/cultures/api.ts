import { apiClient } from '../../lib/api'

export type Zone = 'mountains' | 'hills' | 'valley' | 'plains'

export type Garment = { name: string; description: string }
export type Festival = { name: string; when: string; description: string }

export type Community = {
  slug: string
  zone: Zone
  zone_label: string
  name: string
  self_name: string
  tagline: string
  intro: string
  homeland: string
  language: string
  women: Garment[]
  men: Garment[]
  ornaments: string
  worn_today: string
  festivals: Festival[]
  arts: string[]
  destinations: { slug: string; name: string }[]
  meet_note: string
  food_category: string
  photo: string
  gallery: string[]
  sources: { label: string; url: string }[]
}

export const ZONES: Array<[Zone, string]> = [
  ['mountains', 'Mountains'],
  ['hills', 'Hills'],
  ['valley', 'Kathmandu Valley'],
  ['plains', 'Terai plains'],
]

export const ZONE_ICON: Record<Zone, string> = { mountains: '🏔️', hills: '⛰️', valley: '🛕', plains: '🌾' }

export async function listCommunities(destination?: string) {
  const { data } = await apiClient.get<Community[]>('/cultures', { params: destination ? { destination } : undefined })
  return data
}

export async function getCommunity(slug: string) {
  const { data } = await apiClient.get<Community>(`/cultures/${encodeURIComponent(slug)}`)
  return data
}
