import { apiClient } from '../../lib/api'
import type { MapLocation } from '../explore/api'

export type RideMode = 'bike' | 'car'

export type FareSource = { label: string; url: string; published: string }

export type RideRate = {
  mode: RideMode
  label: string
  per_km: number
  minimum_fare: number | null
  /** `average`: a typical fare. `cap`: the most a ride could cost, so real fares are lower. */
  basis: 'average' | 'cap'
  basis_note: string
  sources: FareSource[]
}

export type StartingPoint = { slug: string; name: string; location: MapLocation }

export type ProviderLinks = {
  name: string
  website: string
  bike_page: string
  car_page: string
  android_app: string
  ios_app: string
}

export type RideOptions = {
  currency: string
  road_factor: number
  max_estimate_km: number
  rates: RideRate[]
  starting_points: StartingPoint[]
  no_ride_destinations: Record<string, string>
  provider: ProviderLinks
}

let cached: Promise<RideOptions> | null = null

/** The options rarely change, so one request per page load is enough. */
export function getRideOptions() {
  if (!cached) {
    cached = apiClient.get('/rides/options').then((response) => response.data as RideOptions)
    cached.catch(() => {
      cached = null
    })
  }
  return cached
}
