import { apiClient } from '../../lib/api'
import type { MapLocation, SourceLink } from '../explore/api'

export type StayKind = 'luxury' | 'heritage' | 'resort' | 'hotel' | 'jungle_lodge' | 'trek_lodge' | 'guesthouse'

export type Recognition = {
  title: string
  detail: string
  year: number
  /** Where the award or list was published. Always at least one. */
  sources: SourceLink[]
}

export type Stay = {
  slug: string
  name: string
  kind: StayKind
  kind_label: string
  destination: { slug: string; name: string }
  area: string
  description: string
  /** The stay's own website (or its operator's page), where travelers book directly. */
  website: string
  location: MapLocation | null
  maps_query: string
  place_slug: string
  altitude_m: number | null
  former_name: string
  /** Key into the credited photo set when there is a photo of the stay itself. */
  photo: string
  recognitions: Recognition[]
  sources: SourceLink[]
}

export type StayArea = {
  destination: { slug: string; name: string }
  name: string
  description: string
  good_for: string
  place_slug: string
  trek_stop: boolean
  maps_query: string
}

export type StayGuide = {
  /** Shown next to every list of stays: how they were sourced, and that YatraLink takes no bookings. */
  notice: string
  kinds: { key: StayKind; label: string; count: number }[]
  destinations: { slug: string; name: string; kind: string; count: number }[]
  stays: Stay[]
  areas: StayArea[]
}

export type StayFilters = { destination?: string; kind?: string; q?: string }

export async function getStayGuide(filters: StayFilters = {}) {
  const params = Object.fromEntries(Object.entries(filters).filter(([, value]) => value))
  const response = await apiClient.get<StayGuide>('/stays', { params })
  return response.data
}
