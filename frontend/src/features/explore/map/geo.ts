import type { MapLocation } from '../api'
import type { UserLocationState } from './useUserLocation'

export type LatLng = { lat: number; lng: number }

const EARTH_RADIUS_KM = 6371

/** Great-circle ("straight line") distance in kilometres. Roads and trails are longer. */
export function distanceKm(from: LatLng, to: LatLng) {
  const toRad = (degrees: number) => (degrees * Math.PI) / 180
  const dLat = toRad(to.lat - from.lat)
  const dLng = toRad(to.lng - from.lng)
  const a =
    Math.sin(dLat / 2) ** 2 + Math.cos(toRad(from.lat)) * Math.cos(toRad(to.lat)) * Math.sin(dLng / 2) ** 2
  return 2 * EARTH_RADIUS_KM * Math.asin(Math.sqrt(a))
}

/** Distance from the traveler to a pin, or null until both are known. */
export function distanceFrom(userLocation: UserLocationState, location: MapLocation | null | undefined) {
  if (userLocation.status !== 'ready' || !location) return null
  return distanceKm(userLocation.position, location)
}

export function formatDistance(km: number) {
  if (km < 1) return `${Math.max(50, Math.round((km * 1000) / 50) * 50)} m`
  if (km < 10) return `${km.toFixed(1)} km`
  return `${Math.round(km).toLocaleString()} km`
}

/** A sensible zoom for a pin: buildings up close, towns wider, treks and parks wider still. */
export function zoomFor(location: MapLocation, kind?: string) {
  if (location.precision === 'point') return 17
  if (kind && /trek|national park/i.test(kind)) return 11
  return 14
}

/** OpenStreetMap's own embeddable map: no API key, no extra library. */
export function embedMapUrl(center: LatLng, zoom: number, withMarker: boolean) {
  // At zoom z one 256px tile spans 360 / 2^z degrees of longitude; show about 3 tiles across.
  const lngSpan = (360 / 2 ** zoom) * 3
  const latSpan = lngSpan * Math.cos((center.lat * Math.PI) / 180) * 0.6
  const bbox = [center.lng - lngSpan / 2, center.lat - latSpan / 2, center.lng + lngSpan / 2, center.lat + latSpan / 2]
    .map((value) => value.toFixed(5))
    .join(',')
  const params = new URLSearchParams({ bbox, layer: 'mapnik' })
  if (withMarker) params.set('marker', `${center.lat},${center.lng}`)
  return `https://www.openstreetmap.org/export/embed.html?${params.toString()}`
}

/**
 * Map links search by name ("Poon Hill, Gandaki Province, Nepal") so Google shows the
 * named place, not a bare pin. The query always ends in Nepal so results stay in Nepal.
 */
function nepalQuery(query: string) {
  const trimmed = query.trim()
  return /,\s*nepal$/i.test(trimmed) ? trimmed : `${trimmed}, Nepal`
}

export function openInMapsUrl(query: string) {
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(nepalQuery(query))}`
}

/** Turn-by-turn directions; Google Maps starts from the traveler's own location. */
export function directionsUrl(query: string) {
  return `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(nepalQuery(query))}`
}
