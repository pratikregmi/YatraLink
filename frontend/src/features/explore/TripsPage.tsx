import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { cancelBooking, listMyBookings, reviewBooking, type Booking } from './api'
import { BOOKING_STATUS_LABELS, CATEGORY_LABELS, formatDay, formatLastDay, initials } from './labels'
import { TripRentals } from '../rentals/TripRentals'
import { TripExperiences } from '../experiences/TripExperiences'
import { PlansSection } from '../trips/PlansSection'
import { getSavedSummaries, isOffline } from '../../lib/offline'
import { TouristShell } from './TouristShell'

type TripsPageProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

function ReviewForm({ booking, onDone }: { booking: Booking; onDone: () => void }) {
  const [rating, setRating] = useState(0)
  const [comment, setComment] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    if (rating < 1) {
      setError('Choose a rating from 1 to 5 stars.')
      return
    }
    setSaving(true)
    setError('')
    try {
      await reviewBooking({ provider_id: booking.provider_id, booking_id: booking.id, rating, comment })
      onDone()
    } catch (submitError) {
      setError(getApiErrorMessage(submitError, 'Could not save your review.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="trip-review" onSubmit={(event) => void handleSubmit(event)}>
      <span>How was your time with {booking.provider_name.split(' ')[0] || 'your guide'}?</span>
      <div className="star-picker" role="radiogroup" aria-label="Rating">
        {[1, 2, 3, 4, 5].map((value) => (
          <button
            type="button"
            key={value}
            role="radio"
            aria-checked={rating === value}
            aria-label={`${value} star${value === 1 ? '' : 's'}`}
            className={value <= rating ? 'is-on' : ''}
            onClick={() => setRating(value)}
          >
            ★
          </button>
        ))}
      </div>
      <textarea
        rows={3}
        maxLength={2000}
        value={comment}
        onChange={(event) => setComment(event.target.value)}
        placeholder="What should other travelers know? (optional)"
      />
      {error && <p className="explore-error" role="alert">{error}</p>}
      <button type="submit" className="tourist-primary" disabled={saving}>
        {saving ? 'Saving…' : 'Post review'}
      </button>
    </form>
  )
}

export function TripsPage({ navigate, onRequireLogin }: TripsPageProps) {
  const { user } = useAuth()
  const [bookings, setBookings] = useState<Booking[] | null>(null)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState<number | null>(null)
  const [reviewingId, setReviewingId] = useState<number | null>(null)

  const load = useCallback(() => {
    listMyBookings()
      .then((data) => {
        setBookings(data)
        setError('')
      })
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load your trips.')))
  }, [])

  useEffect(() => {
    if (user) load()
  }, [user, load])

  const cancel = async (booking: Booking) => {
    if (!window.confirm(`Cancel your request with ${booking.provider_name}?`)) return
    setBusyId(booking.id)
    try {
      await cancelBooking(booking.id)
      load()
    } catch (cancelError) {
      setError(getApiErrorMessage(cancelError, 'Could not cancel this booking.'))
    } finally {
      setBusyId(null)
    }
  }

  if (!user) {
    return (
      <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="trips">
        <div className="guides-locked guides-locked--page">
          <span aria-hidden="true">🔒</span>
          <div>
            <strong>Log in to see your trips</strong>
            <p>Your booking requests and their status appear here.</p>
          </div>
          <button type="button" className="tourist-primary" onClick={onRequireLogin}>Log in</button>
        </div>
        {isOffline() && getSavedSummaries() && (
          <section className="trips-page">
            <PlansSection navigate={navigate} />
          </section>
        )}
      </TouristShell>
    )
  }

  const upcoming = bookings?.filter((booking) => booking.status === 'requested' || booking.status === 'accepted') ?? []
  const past = bookings?.filter((booking) => !upcoming.includes(booking)) ?? []

  const renderTrip = (booking: Booking) => (
    <article className="trip-card" key={booking.id}>
      <span className="guide-card-avatar" aria-hidden="true">{initials(booking.provider_name)}</span>
      <div className="trip-card-body">
        <div className="trip-card-top">
          <button
            type="button"
            className="trip-guide-link"
            onClick={() => navigate(`/guides/${booking.provider_id}`)}
          >
            {booking.provider_name || 'Guide'}
          </button>
          <span className={`trip-status trip-status--${booking.status}`}>{BOOKING_STATUS_LABELS[booking.status]}</span>
        </div>
        <span className="trip-card-meta">
          {booking.provider_category ? `${CATEGORY_LABELS[booking.provider_category]} · ` : ''}
          {formatDay(booking.start_date)} – {formatLastDay(booking.end_date)} · ${Number(booking.price_snapshot).toFixed(2)}
        </span>
        {booking.notes && <p className="trip-notes">“{booking.notes}”</p>}

        <div className="trip-actions">
          {(booking.status === 'requested' || booking.status === 'accepted') && (
            <button
              type="button"
              className="tourist-link-button tourist-link-button--danger"
              disabled={busyId === booking.id}
              onClick={() => void cancel(booking)}
            >
              {busyId === booking.id ? 'Cancelling…' : 'Cancel request'}
            </button>
          )}
          {booking.status === 'completed' && booking.has_review && <span className="booking-note">✓ You reviewed this trip</span>}
          {booking.status === 'completed' && !booking.has_review && reviewingId !== booking.id && (
            <button type="button" className="tourist-primary" onClick={() => setReviewingId(booking.id)}>
              Leave a review
            </button>
          )}
        </div>
        {reviewingId === booking.id && (
          <ReviewForm
            booking={booking}
            onDone={() => {
              setReviewingId(null)
              load()
            }}
          />
        )}
      </div>
    </article>
  )

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="trips">
      <section className="trips-page">
        <div className="explore-results-heading">
          <div>
            <span className="explore-eyebrow">Your journey</span>
            <h1>My trips</h1>
          </div>
          <button type="button" className="tourist-primary" onClick={() => navigate('/explore')}>Plan another trip</button>
        </div>

        <PlansSection navigate={navigate} userId={user.id} />

        {error && <p className="explore-error" role="alert">{error}</p>}
        {!bookings && !error && <div className="explore-skeleton-grid">{[0, 1].map((key) => <span key={key} />)}</div>}

        {bookings && bookings.length === 0 && (
          <div className="explore-empty">
            <strong>No guide trips yet.</strong>
            <p>Pick a destination, find a guide who speaks your language, and send a booking request.</p>
            <button type="button" className="tourist-primary" onClick={() => navigate('/explore')}>Explore Nepal</button>
          </div>
        )}

        {upcoming.length > 0 && (
          <>
            <h2 className="destination-section-title">Upcoming and pending</h2>
            <div className="trip-list">{upcoming.map(renderTrip)}</div>
          </>
        )}
        {past.length > 0 && (
          <>
            <h2 className="destination-section-title">Past and closed</h2>
            <div className="trip-list">{past.map(renderTrip)}</div>
          </>
        )}

        <TripExperiences navigate={navigate} />
        <TripRentals navigate={navigate} />
      </section>
    </TouristShell>
  )
}
