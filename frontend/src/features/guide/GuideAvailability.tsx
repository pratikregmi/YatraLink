import { useEffect, useMemo, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { addDays, type Booking } from '../explore/api'
import { formatRange, localToday } from '../explore/tripDates'
import { listMyAvailability, setAvailability, setAvailabilityRange, type AvailabilityDay } from './api'

type GuideCalendarProps = {
  bookings: Booking[]
  onOpenRequests: () => void
}

type Month = { year: number; month: number } // month is 0-based
type DayState = 'past' | 'booked' | 'requested' | 'blocked' | 'open'

const MONTHS_AHEAD = 12
const WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
// Written from the guide's side.
const BOOKING_LABEL: Record<string, string> = { requested: 'Waiting for your answer', accepted: 'Accepted' }
const STATE_LABEL: Record<DayState, string> = { past: '', booked: 'Booked', requested: 'Request', blocked: 'Blocked', open: '' }

function iso(year: number, month: number, day: number) {
  return `${year}-${String(month + 1).padStart(2, '0')}-${String(day).padStart(2, '0')}`
}

function shiftMonth({ year, month }: Month, by: number): Month {
  const total = year * 12 + month + by
  return { year: Math.floor(total / 12), month: total % 12 }
}

function monthIndex({ year, month }: Month) {
  return year * 12 + month
}

function longDay(day: string) {
  return new Date(`${day}T00:00:00Z`).toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' })
}

/** Bookings that cover a day. Bookings run from a UTC midnight to the midnight after the last day. */
function bookingsOn(day: string, bookings: Booking[]) {
  return bookings.filter((booking) => {
    if (booking.status !== 'accepted' && booking.status !== 'requested') return false
    return day >= booking.start_date.slice(0, 10) && day < booking.end_date.slice(0, 10)
  })
}

function lastDayOf(booking: Booking) {
  return addDays(booking.end_date.slice(0, 10), -1)
}

/** A month calendar of bookings, requests and blocked days. Tap an open day to block it, a blocked day to open it. */
export function GuideAvailability({ bookings, onOpenRequests }: GuideCalendarProps) {
  const [today] = useState(localToday)
  const first = useMemo<Month>(() => ({ year: Number(today.slice(0, 4)), month: Number(today.slice(5, 7)) - 1 }), [today])
  const [shown, setShown] = useState<Month>(first)
  const [blocked, setBlocked] = useState<Map<string, AvailabilityDay>>(new Map())
  const [selected, setSelected] = useState<string | null>(null)
  const [note, setNote] = useState('')
  const [status, setStatus] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState<string | null>(null)
  const [range, setRange] = useState({ first: '', last: '', note: '' })
  const [rangeBusy, setRangeBusy] = useState(false)
  const [reloads, setReloads] = useState(0)

  const monthStart = iso(shown.year, shown.month, 1)
  const daysInMonth = new Date(Date.UTC(shown.year, shown.month + 1, 0)).getUTCDate()
  const monthEnd = iso(shown.year, shown.month, daysInMonth)

  useEffect(() => {
    let active = true
    listMyAvailability(monthStart, monthEnd)
      .then((rows) => {
        if (!active) return
        const fresh = rows.filter((row) => row.is_blocked).map((row) => [row.day, row] as const)
        setBlocked((current) => new Map([...[...current].filter(([day]) => day < monthStart || day > monthEnd), ...fresh]))
        setError('')
      })
      .catch((loadError) => active && setError(getApiErrorMessage(loadError, 'Could not load your calendar.')))
    return () => {
      active = false
    }
  }, [monthStart, monthEnd, reloads])

  const stateOf = (day: string): DayState => {
    if (day < today) return 'past'
    const covering = bookingsOn(day, bookings)
    if (covering.some((booking) => booking.status === 'accepted')) return 'booked'
    if (blocked.has(day)) return 'blocked'
    if (covering.length > 0) return 'requested'
    return 'open'
  }

  const toggle = async (day: string, block: boolean, dayNote = '') => {
    setSaving(day)
    setError('')
    const before = new Map(blocked)
    // Show the change straight away; put it back if saving fails.
    setBlocked((current) => {
      const next = new Map(current)
      if (block) next.set(day, { id: 0, provider_id: 0, day, is_blocked: true, note: dayNote || null })
      else next.delete(day)
      return next
    })
    try {
      const saved = await setAvailability(day, block, dayNote)
      if (block) setBlocked((current) => new Map(current).set(day, saved))
      setStatus(block ? `${longDay(day)} is blocked. Travelers can’t request you that day.` : `${longDay(day)} is open for requests again.`)
    } catch (saveError) {
      setBlocked(before)
      setError(getApiErrorMessage(saveError, 'Could not save that day.'))
    } finally {
      setSaving(null)
    }
  }

  const tap = (day: string) => {
    const state = stateOf(day)
    if (state === 'past') return
    setSelected(day)
    setNote(blocked.get(day)?.note ?? '')
    // Booked days open their details; open and blocked days switch with one tap.
    if (state === 'open') void toggle(day, true)
    else if (state === 'blocked') void toggle(day, false)
    else setStatus('')
  }

  const saveNote = (event: FormEvent) => {
    event.preventDefault()
    if (selected) void toggle(selected, true, note)
  }

  const applyRange = async (block: boolean) => {
    if (!range.first || !range.last) return setError('Choose the first and last day.')
    setRangeBusy(true)
    setError('')
    try {
      await setAvailabilityRange(range.first, range.last, block, block ? range.note : undefined)
      setStatus(block ? `Blocked ${formatRange(range.first, range.last)}.` : `Opened ${formatRange(range.first, range.last)} for requests.`)
      setShown({ year: Number(range.first.slice(0, 4)), month: Number(range.first.slice(5, 7)) - 1 })
      setRange({ first: '', last: '', note: '' })
      setReloads((count) => count + 1)
    } catch (rangeError) {
      setError(getApiErrorMessage(rangeError, 'Could not update those days.'))
    } finally {
      setRangeBusy(false)
    }
  }

  // Next 30 days at a glance.
  const summary = useMemo(() => {
    const counts = { booked: 0, requested: 0, blocked: 0, open: 0 }
    for (let offset = 0; offset < 30; offset += 1) {
      const day = addDays(today, offset)
      const covering = bookingsOn(day, bookings)
      if (covering.some((booking) => booking.status === 'accepted')) counts.booked += 1
      else if (blocked.has(day)) counts.blocked += 1
      else if (covering.length > 0) counts.requested += 1
      else counts.open += 1
    }
    return counts
  }, [today, bookings, blocked])

  const offset = (new Date(Date.UTC(shown.year, shown.month, 1)).getUTCDay() + 6) % 7
  const cells: Array<string | null> = [...Array.from({ length: offset }, () => null), ...Array.from({ length: daysInMonth }, (_, index) => iso(shown.year, shown.month, index + 1))]
  const monthTitle = new Date(Date.UTC(shown.year, shown.month, 1)).toLocaleDateString(undefined, { month: 'long', year: 'numeric', timeZone: 'UTC' })
  const selectedState = selected ? stateOf(selected) : null
  const selectedBookings = selected ? bookingsOn(selected, bookings) : []

  return (
    <div className="dashboard-panel guide-calendar">
      <div className="calendar-summary" aria-label="Next 30 days">
        <span><strong>{summary.booked}</strong> booked</span>
        <span><strong>{summary.requested}</strong> waiting for you</span>
        <span><strong>{summary.blocked}</strong> blocked</span>
        <span><strong>{summary.open}</strong> open</span>
        <small>in the next 30 days</small>
      </div>

      <p className="booking-note">Tap an open day to block it, or a blocked day to open it again. Travelers searching by date only see you on open days.</p>

      <div className="calendar-month">
        <header className="calendar-head">
          <button type="button" aria-label="Previous month" disabled={monthIndex(shown) <= monthIndex(first)} onClick={() => setShown(shiftMonth(shown, -1))}>‹</button>
          <h3 aria-live="polite">{monthTitle}</h3>
          <button type="button" aria-label="Next month" disabled={monthIndex(shown) >= monthIndex(first) + MONTHS_AHEAD} onClick={() => setShown(shiftMonth(shown, 1))}>›</button>
        </header>
        <div className="calendar-grid" role="grid" aria-label={monthTitle}>
          {WEEKDAYS.map((name) => (
            <span key={name} className="calendar-weekday" role="columnheader">{name}</span>
          ))}
          {cells.map((day, index) =>
            day === null ? (
              <span key={`pad-${index}`} className="calendar-pad" aria-hidden="true" />
            ) : (
              <button
                type="button"
                key={day}
                data-day={day}
                role="gridcell"
                className={`calendar-day calendar-day--${stateOf(day)}${day === today ? ' is-today' : ''}${day === selected ? ' is-selected' : ''}`}
                disabled={stateOf(day) === 'past' || saving === day}
                aria-label={`${longDay(day)}${STATE_LABEL[stateOf(day)] ? `, ${STATE_LABEL[stateOf(day)].toLowerCase()}` : stateOf(day) === 'open' ? ', open' : ''}`}
                aria-pressed={day === selected}
                onClick={() => tap(day)}
              >
                <span className="calendar-day-number">{Number(day.slice(8))}</span>
                {STATE_LABEL[stateOf(day)] && <span className="calendar-day-label">{STATE_LABEL[stateOf(day)]}</span>}
              </button>
            ),
          )}
        </div>
        <ul className="calendar-legend">
          <li><span className="calendar-swatch calendar-swatch--open" /> Open</li>
          <li><span className="calendar-swatch calendar-swatch--blocked" /> Blocked by you</li>
          <li><span className="calendar-swatch calendar-swatch--requested" /> Request waiting</li>
          <li><span className="calendar-swatch calendar-swatch--booked" /> Accepted booking</li>
        </ul>
      </div>

      {status && <p className="calendar-status" role="status">{status}</p>}
      {error && <p className="explore-error" role="alert">{error}</p>}

      {selected && selectedState && selectedState !== 'past' && (
        <section className="calendar-detail" aria-label={longDay(selected)}>
          <h3>{longDay(selected)}</h3>
          {selectedBookings.map((booking) => (
            <div key={booking.id} className="calendar-booking">
              <span>
                <strong>{booking.tourist_name || 'A traveler'}</strong> · {formatRange(booking.start_date.slice(0, 10), lastDayOf(booking))}
              </span>
              <em className={`calendar-pill calendar-pill--${booking.status}`}>{BOOKING_LABEL[booking.status] ?? booking.status}</em>
              {booking.status === 'requested' && (
                <button type="button" className="tourist-link-button" onClick={onOpenRequests}>Answer in Requests →</button>
              )}
            </div>
          ))}
          {selectedState === 'blocked' && (
            <form className="calendar-note" onSubmit={saveNote}>
              <input value={note} maxLength={255} placeholder="Private note, e.g. family wedding" aria-label="Private note for this day" onChange={(event) => setNote(event.target.value)} />
              <button type="submit" className="tourist-secondary" disabled={saving === selected}>Save note</button>
              <button type="button" className="tourist-link-button" disabled={saving === selected} onClick={() => void toggle(selected, false)}>Open this day</button>
            </form>
          )}
          {selectedState === 'open' && (
            <button type="button" className="tourist-link-button" disabled={saving === selected} onClick={() => void toggle(selected, true)}>Block this day</button>
          )}
          {selectedState === 'requested' && (
            <p className="booking-note">A traveler asked for this day. Accept or decline in Requests. You can still block it if you can’t work.</p>
          )}
          {selectedState === 'requested' && (
            <button type="button" className="tourist-link-button" disabled={saving === selected} onClick={() => void toggle(selected, true)}>Block this day</button>
          )}
        </section>
      )}

      <form
        className="calendar-range"
        onSubmit={(event) => {
          event.preventDefault()
          void applyRange(true)
        }}
      >
        <h3>Away for a while?</h3>
        <p className="booking-note">Block up to 60 days in one go, for a long trek or a festival at home.</p>
        <div className="calendar-range-fields">
          <label>
            <span>First day</span>
            <input type="date" min={today} value={range.first} onChange={(event) => setRange({ ...range, first: event.target.value, last: range.last && range.last >= event.target.value ? range.last : event.target.value })} />
          </label>
          <label>
            <span>Last day</span>
            <input type="date" min={range.first || today} value={range.last} onChange={(event) => setRange({ ...range, last: event.target.value })} />
          </label>
          <label className="calendar-range-note">
            <span>Private note</span>
            <input value={range.note} maxLength={255} placeholder="Optional" onChange={(event) => setRange({ ...range, note: event.target.value })} />
          </label>
        </div>
        <div className="calendar-range-actions">
          <button type="submit" className="tourist-primary" disabled={rangeBusy}>Block these days</button>
          <button type="button" className="tourist-link-button" disabled={rangeBusy} onClick={() => void applyRange(false)}>Open these days</button>
        </div>
      </form>
    </div>
  )
}
