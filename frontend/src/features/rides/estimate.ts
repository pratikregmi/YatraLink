import type { LatLng } from '../explore/map/geo'
import { distanceKm } from '../explore/map/geo'
import type { ProviderLinks, RideMode, RideOptions, RideRate, StartingPoint } from './api'

export type FareEstimate = { rate: RideRate; amount: number }

export type RideEstimate = {
  straightKm: number
  roadKm: number
  tooFar: boolean
  fares: FareEstimate[]
}

const roundTo10 = (value: number) => Math.round(value / 10) * 10
const roundUpTo10 = (value: number) => Math.ceil(value / 10) * 10

/** Applies the backend's sourced per-km figures to an approximate road distance. */
export function estimateRide(options: RideOptions, from: LatLng, to: LatLng): RideEstimate {
  const straightKm = distanceKm(from, to)
  const roadKm = straightKm * options.road_factor
  const tooFar = roadKm > options.max_estimate_km
  const fares = tooFar
    ? []
    : options.rates.map((rate) => {
        const distanceFare = rate.per_km * roadKm
        const amount =
          rate.basis === 'cap'
            ? roundUpTo10(Math.max(rate.minimum_fare ?? 0, distanceFare))
            : Math.max(10, roundTo10(distanceFare))
        return { rate, amount }
      })
  return { straightKm, roadKm, tooFar, fares }
}

export function nearestStartingPoint(points: StartingPoint[], to: LatLng) {
  let best: StartingPoint | null = null
  let bestKm = Infinity
  for (const point of points) {
    const km = distanceKm(point.location, to)
    if (km < bestKm) {
      best = point
      bestKm = km
    }
  }
  return best
}

/** On a phone the link opens the Pathao app (or its store page); on a computer, Pathao's site. */
export function pathaoLink(provider: ProviderLinks, mode: RideMode) {
  const agent = typeof navigator === 'undefined' ? '' : navigator.userAgent
  if (/android/i.test(agent)) return provider.android_app
  if (/iphone|ipad|ipod/i.test(agent)) return provider.ios_app
  return mode === 'bike' ? provider.bike_page : provider.car_page
}

export function isPhone() {
  return typeof navigator !== 'undefined' && /android|iphone|ipad|ipod/i.test(navigator.userAgent)
}

export function formatRupees(amount: number) {
  return `Rs ${amount.toLocaleString('en-IN')}`
}
