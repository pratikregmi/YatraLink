import { useCallback, useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { formatDay } from '../explore/labels'
import { formatRupees } from '../rentals/api'
import { BOOKING_STATUS_LABEL, listExperienceBookings, setExperienceBookingStatus, type ExperienceBooking } from './api'
import '../rentals/rentals.css'

/** The traveler's experience requests, shown on My trips. */
export function TripExperiences({ navigate }: { navigate: (path: string) => void }) {
  const [bookings, setBookings] = useState<ExperienceBooking[] | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<number | null>(null)

  const load = useCallback(() => {
    listExperienceBookings()
      .then((data) => {
        setBookings(data)
        setError('')
      })
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load your experiences.')))
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const cancel = async (item: ExperienceBooking) => {
    if (!window.confirm(`Cancel your place on “${item.experience.title}” with ${item.guide.name}?`)) return
    setBusy(item.id)
    try {
      await setExperienceBookingStatus(item.id, 'cancelled')
      load()
    } catch (cancelError) {
      setError(getApiErrorMessage(cancelError, 'Could not cancel this booking.'))
    } finally {
      setBusy(null)
    }
  }

  return (
    <section className="trip-rentals" aria-labelledby="trip-experiences-title">
      <div className="destination-stays-heading">
        <h2 id="trip-experiences-title" className="destination-section-title">
          Local experiences
        </h2>
        <button type="button" className="tourist-link-button" onClick={() => navigate('/experiences')}>
          Find an experience →
        </button>
      </div>
      {error && (
        <p className="explore-error" role="alert">
          {error}
        </p>
      )}
      {bookings !== null && bookings.length === 0 && (
        <p className="booking-note">No experiences yet. Join a cooking class, a craft workshop or a walk with a local guide.</p>
      )}
      {bookings && bookings.length > 0 && (
        <div className="trip-list">
          {bookings.map((item) => (
            <article className="trip-card" key={item.id}>
              <span className="guide-card-avatar" aria-hidden="true">✳️</span>
              <div className="trip-card-body">
                <div className="trip-card-top">
                  <button type="button" className="trip-guide-link" onClick={() => navigate(`/experiences/${item.experience.id}`)}>
                    {item.experience.title}
                  </button>
                  <span className={`trip-status trip-status--${item.status}`}>{BOOKING_STATUS_LABEL[item.status]}</span>
                </div>
                <span className="trip-card-meta">
                  {formatDay(item.day)}
                  {item.experience.start_time ? ` at ${item.experience.start_time}` : ''} · {item.people} {item.people === 1 ? 'person' : 'people'} ·{' '}
                  {formatRupees(item.price_snapshot)} to pay {item.guide.name} on the day
                </span>
                <span className="trip-card-meta">
                  📍 Meet at {item.experience.meeting_point}, {item.experience.destination.name}
                </span>
                {(item.status === 'requested' || item.status === 'accepted') && (
                  <div className="trip-actions">
                    <button
                      type="button"
                      className="tourist-link-button tourist-link-button--danger"
                      disabled={busy === item.id}
                      onClick={() => void cancel(item)}
                    >
                      Cancel
                    </button>
                  </div>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  )
}
