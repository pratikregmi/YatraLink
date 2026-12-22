import { useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import type { Booking, BookingStatus } from '../explore/api'
import { BOOKING_STATUS_LABELS, formatDay, formatLastDay, initials } from '../explore/labels'
import { setBookingStatus } from './api'

type GuideRequestsProps = {
  bookings: Booking[]
  onChanged: () => void
}

const CONFIRM_TEXT: Partial<Record<BookingStatus, string>> = {
  declined: 'Decline this request? The traveler will be told by email.',
  cancelled: 'Cancel this confirmed booking? The traveler will be told by email.',
}

export function GuideRequests({ bookings, onChanged }: GuideRequestsProps) {
  const [busy, setBusy] = useState<number | null>(null)
  const [error, setError] = useState('')
  const [now] = useState(() => Date.now())

  const act = async (booking: Booking, status: BookingStatus) => {
    const confirmText = CONFIRM_TEXT[status]
    if (confirmText && !window.confirm(confirmText)) return
    setBusy(booking.id)
    setError('')
    try {
      await setBookingStatus(booking.id, status)
      onChanged()
    } catch (actionError) {
      setError(getApiErrorMessage(actionError, 'Could not update this booking.'))
    } finally {
      setBusy(null)
    }
  }

  const pending = bookings.filter((booking) => booking.status === 'requested')
  const upcoming = bookings.filter((booking) => booking.status === 'accepted')
  const history = bookings.filter((booking) => !pending.includes(booking) && !upcoming.includes(booking))

  const row = (booking: Booking) => {
    const ended = Date.parse(booking.end_date) <= now
    return (
      <article className="trip-card" key={booking.id}>
        <span className="guide-card-avatar" aria-hidden="true">{initials(booking.tourist_name)}</span>
        <div className="trip-card-body">
          <div className="trip-card-top">
            <strong className="trip-guide-link">{booking.tourist_name || 'Traveler'}</strong>
            <span className={`trip-status trip-status--${booking.status}`}>
              {booking.status === 'requested' ? 'Needs your answer' : BOOKING_STATUS_LABELS[booking.status]}
            </span>
          </div>
          <span className="trip-card-meta">
            {formatDay(booking.start_date)} – {formatLastDay(booking.end_date)} · ${Number(booking.price_snapshot).toFixed(2)}
          </span>
          {booking.notes && <p className="trip-notes">“{booking.notes}”</p>}
          <div className="trip-actions">
            {booking.status === 'requested' && (
              <>
                <button type="button" className="tourist-primary" disabled={busy === booking.id} onClick={() => void act(booking, 'accepted')}>
                  Accept
                </button>
                <button
                  type="button"
                  className="tourist-link-button tourist-link-button--danger"
                  disabled={busy === booking.id}
                  onClick={() => void act(booking, 'declined')}
                >
                  Decline
                </button>
              </>
            )}
            {booking.status === 'accepted' && (
              <>
                <button
                  type="button"
                  className="tourist-primary"
                  disabled={busy === booking.id || !ended}
                  title={ended ? undefined : 'Available after the last day of the trip'}
                  onClick={() => void act(booking, 'completed')}
                >
                  Mark as completed
                </button>
                {!ended && <span className="booking-note">You can complete it after the last day.</span>}
                <button
                  type="button"
                  className="tourist-link-button tourist-link-button--danger"
                  disabled={busy === booking.id}
                  onClick={() => void act(booking, 'cancelled')}
                >
                  Cancel booking
                </button>
              </>
            )}
            {booking.status === 'completed' && (
              <span className="booking-note">{booking.has_review ? '✓ The traveler left a review' : 'Waiting for the traveler’s review'}</span>
            )}
          </div>
        </div>
      </article>
    )
  }

  return (
    <div className="dashboard-panel">
      {error && <p className="explore-error" role="alert">{error}</p>}
      {bookings.length === 0 && (
        <div className="explore-empty">
          <strong>No booking requests yet.</strong>
          <p>When a traveler requests you, it appears here and you’ll get an email.</p>
        </div>
      )}
      {pending.length > 0 && (
        <>
          <h2 className="destination-section-title">New requests ({pending.length})</h2>
          <div className="trip-list">{pending.map(row)}</div>
        </>
      )}
      {upcoming.length > 0 && (
        <>
          <h2 className="destination-section-title">Confirmed</h2>
          <div className="trip-list">{upcoming.map(row)}</div>
        </>
      )}
      {history.length > 0 && (
        <>
          <h2 className="destination-section-title">History</h2>
          <div className="trip-list">{history.map(row)}</div>
        </>
      )}
    </div>
  )
}
