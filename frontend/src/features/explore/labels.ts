import type { ProviderCategory } from '../../lib/api'
import type { BookingStatus, TrustLevel } from './api'

export const CATEGORY_LABELS: Record<ProviderCategory, string> = {
  guide: 'Local guide',
  sherpa: 'Sherpa',
  trekking_guide: 'Trekking guide',
  porter: 'Porter',
  driver: 'Driver',
}

// Wording mirrors the backend rule: the level counts approved verification records only.
export const TRUST_LABELS: Record<TrustLevel, { label: string; detail: string }> = {
  unverified: { label: 'Not yet verified', detail: 'No verification checks have been approved for this profile yet.' },
  basic: { label: '1 check approved', detail: 'One verification check has been approved by the YatraLink team.' },
  medium: { label: '2+ checks approved', detail: 'Two or more verification checks have been approved by the YatraLink team.' },
  high: { label: '4+ checks approved', detail: 'Four or more verification checks have been approved by the YatraLink team.' },
}

export const BOOKING_STATUS_LABELS: Record<BookingStatus, string> = {
  requested: 'Waiting for the guide',
  accepted: 'Confirmed',
  declined: 'Declined',
  cancelled: 'Cancelled',
  completed: 'Completed',
}

export function initials(name: string) {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (parts.length === 0) return '?'
  return (parts[0][0] + (parts.length > 1 ? parts[parts.length - 1][0] : '')).toUpperCase()
}

export function formatRate(rate: string | null) {
  if (rate === null) return null
  const value = Number(rate)
  return Number.isFinite(value) ? `$${value % 1 === 0 ? value.toFixed(0) : value.toFixed(2)}` : null
}

export function formatDay(iso: string) {
  return new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })
}

/** Bookings store an exclusive end; show the last included day. */
export function formatLastDay(iso: string) {
  const date = new Date(iso)
  date.setUTCDate(date.getUTCDate() - 1)
  return date.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' })
}

export function destinationTone(slug: string) {
  const tones: Record<string, string> = {
    kathmandu: 'tone-temple',
    patan: 'tone-brick',
    bhaktapur: 'tone-brick',
    nagarkot: 'tone-dawn',
    pokhara: 'tone-lake',
    'annapurna-region': 'tone-snow',
    'everest-region': 'tone-snow',
    chitwan: 'tone-jungle',
    lumbini: 'tone-dawn',
    kirtipur: 'tone-brick',
    dhulikhel: 'tone-dawn',
    bandipur: 'tone-brick',
    manang: 'tone-snow',
    mustang: 'tone-dawn',
  }
  return tones[slug] ?? 'tone-temple'
}
