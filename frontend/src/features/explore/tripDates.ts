// The traveler's trip dates, remembered for this browser tab so the guide list and the
// booking form agree. Dates are plain calendar days ('YYYY-MM-DD').
import { addDays } from './api'

const TRIP_DATES_KEY = 'yatra-trip-dates'

export type TripDates = { first: string; last: string }

/** Today's calendar day where the traveler is, not in UTC. */
export function localToday() {
  const now = new Date()
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(now.getDate()).padStart(2, '0')}`
}

export function readTripDates(): TripDates {
  try {
    const saved = JSON.parse(window.sessionStorage.getItem(TRIP_DATES_KEY) ?? 'null') as TripDates | null
    if (saved && /^\d{4}-\d{2}-\d{2}$/.test(saved.first) && /^\d{4}-\d{2}-\d{2}$/.test(saved.last) && saved.first >= localToday()) {
      return saved
    }
  } catch {
    // Ignore anything unreadable.
  }
  return { first: '', last: '' }
}

export function saveTripDates(dates: TripDates) {
  if (dates.first && dates.last) window.sessionStorage.setItem(TRIP_DATES_KEY, JSON.stringify(dates))
  else window.sessionStorage.removeItem(TRIP_DATES_KEY)
}

export function isCompleteRange(dates: TripDates) {
  return Boolean(dates.first && dates.last && dates.last >= dates.first)
}

/** '2027-03-04' → '4 Mar' (adds the year when it isn't this year). */
export function formatCalendarDay(day: string) {
  const date = new Date(`${day}T00:00:00Z`)
  const sameYear = date.getUTCFullYear() === new Date().getFullYear()
  return date.toLocaleDateString(undefined, { day: 'numeric', month: 'short', timeZone: 'UTC', ...(sameYear ? {} : { year: 'numeric' }) })
}

/** '2027-01-29', '2027-01-30' → 'Jan 29 – 30, 2027' in the traveler's own language. */
export function formatRange(first: string, last: string) {
  if (first === last) return formatCalendarDay(first)
  const start = new Date(`${first}T00:00:00Z`)
  const end = new Date(`${last}T00:00:00Z`)
  const thisYear = new Date().getFullYear()
  const sameYear = start.getUTCFullYear() === thisYear && end.getUTCFullYear() === thisYear
  return new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short', timeZone: 'UTC', ...(sameYear ? {} : { year: 'numeric' }) }).formatRange(start, end)
}

/** Sorted days → runs of consecutive days. */
export function toRanges(days: string[]): TripDates[] {
  const ranges: TripDates[] = []
  for (const day of days) {
    const current = ranges.at(-1)
    if (current && addDays(current.last, 1) === day) current.last = day
    else ranges.push({ first: day, last: day })
  }
  return ranges
}
