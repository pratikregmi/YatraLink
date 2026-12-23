import { openInMapsUrl } from '../explore/map/geo'

/**
 * Outside sites where travelers can compare prices and availability. YatraLink has no
 * deal with either; these are plain search links that open in a new tab.
 */
export function compareLinks(placeName: string) {
  const query = `${placeName}, Nepal`
  return [
    { label: 'Booking.com', url: `https://www.booking.com/searchresults.html?ss=${encodeURIComponent(query)}` },
    { label: 'Google Maps', url: openInMapsUrl(`hotels in ${placeName}`) },
  ]
}

// Booking sites know towns, not trekking regions: search the region's main lodge town instead.
const COMPARE_TOWN: Record<string, string> = {
  'everest-region': 'Namche Bazaar',
  'annapurna-region': 'Ghandruk',
  manang: 'Manang',
  mustang: 'Jomsom',
}

export function compareTownFor(destinationSlug: string, destinationName: string) {
  return COMPARE_TOWN[destinationSlug] ?? destinationName
}

export function formatAltitude(metres: number, approximate = false) {
  return `${approximate ? 'about ' : ''}${metres.toLocaleString('en-US')} m`
}

export function formatSourceDate(iso: string) {
  if (!iso) return ''
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })
}

export const KIND_ICON: Record<string, string> = {
  luxury: '✦',
  heritage: '🏛️',
  resort: '🌿',
  hotel: '🏨',
  jungle_lodge: '🦏',
  trek_lodge: '🏔️',
  guesthouse: '🏡',
}
