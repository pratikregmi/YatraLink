import { useEffect, useRef, useState, type FormEvent } from 'react'

import { getApiErrorMessage, getApiErrorStatus } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import {
  addDays,
  dayCount,
  getBusyDays,
  getGuide,
  getGuideReviews,
  listDestinations,
  requestBooking,
  type Booking,
  type DestinationSummary,
  type Guide,
  type GuideReview,
} from './api'
import { RatingSummary, TrustBadge } from './GuideCard'
import { CATEGORY_LABELS, formatDay, formatLastDay, formatRate, initials } from './labels'
import { TouristShell } from './TouristShell'
import { formatCalendarDay, formatRange, isCompleteRange, localToday, readTripDates, saveTripDates, toRanges } from './tripDates'
import { AddToTrip } from '../trips/AddToTrip'
import { MessageButton } from '../messages/MessageButton'

type GuideProfilePageProps = {
  guideId: number
  navigate: (path: string) => void
  onRequireLogin: () => void
}

// How far ahead the form looks for taken days.
const CALENDAR_DAYS = 180
const SHOWN_RANGES = 6

/** Dates the traveler searched with (from the guide list link), else the ones remembered for this tab. */
function startingDates() {
  const params = new URLSearchParams(window.location.search)
  const linked = { first: params.get('first') ?? '', last: params.get('last') ?? '' }
  const dates = isCompleteRange(linked) && linked.first >= localToday() ? linked : readTripDates()
  return isCompleteRange(dates) ? dates : { first: '', last: '' }
}

function BookingForm({ guide, onBooked }: { guide: Guide; onBooked: (booking: Booking) => void }) {
  const [initial] = useState(startingDates)
  const [firstDay, setFirstDay] = useState(initial.first)
  const [lastDay, setLastDay] = useState(initial.last)
  const [busy, setBusy] = useState<string[] | null>(null)

  useEffect(() => {
    let active = true
    const start = localToday()
    getBusyDays(guide.id, start, addDays(start, CALENDAR_DAYS))
      .then((days) => active && setBusy(days))
      .catch(() => active && setBusy(null))
    return () => {
      active = false
    }
  }, [guide.id])

  const clashes = busy && firstDay && lastDay ? busy.filter((day) => day >= firstDay && day <= lastDay) : []
  const takenRanges = busy ? toRanges(busy) : []
  const [notes, setNotes] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  // Blocks a second submit before React has re-rendered the disabled button.
  const sending = useRef(false)

  const days = firstDay && lastDay ? dayCount(firstDay, lastDay) : 0
  const rate = guide.daily_rate === null ? null : Number(guide.daily_rate)
  const estimate = rate !== null && days > 0 ? rate * days : null

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    if (sending.current) return
    if (!firstDay || !lastDay) {
      setError('Choose your first and last day.')
      return
    }
    if (days < 1) {
      setError('The last day must be on or after the first day.')
      return
    }
    if (clashes.length > 0) {
      setError('Some of those days are already taken. Choose other dates.')
      return
    }
    if (days > 60) {
      setError('Requests can cover up to 60 days. Split longer trips into several requests.')
      return
    }
    sending.current = true
    setSubmitting(true)
    setError('')
    try {
      onBooked(await requestBooking({ provider_id: guide.id, first_day: firstDay, last_day: lastDay, notes }))
    } catch (submitError) {
      setError(getApiErrorMessage(submitError, 'Could not send your request.'))
    } finally {
      sending.current = false
      setSubmitting(false)
    }
  }

  if (rate === null) {
    return (
      <p className="booking-note">This guide hasn’t set a daily rate yet, so online requests aren’t available.</p>
    )
  }

  return (
    <form className="booking-form" onSubmit={(event) => void handleSubmit(event)}>
      <div className="booking-dates">
        <label>
          <span>First day</span>
          <input
            type="date"
            min={localToday()}
            value={firstDay}
            onChange={(event) => {
              const first = event.target.value
              const last = !lastDay || first > lastDay ? first : lastDay
              setFirstDay(first)
              setLastDay(last)
              saveTripDates({ first, last })
              setError('')
            }}
            required
          />
        </label>
        <label>
          <span>Last day</span>
          <input
            type="date"
            min={firstDay || localToday()}
            value={lastDay}
            onChange={(event) => {
              setLastDay(event.target.value)
              if (firstDay) saveTripDates({ first: firstDay, last: event.target.value })
              setError('')
            }}
            required
          />
        </label>
      </div>
      {clashes.length > 0 ? (
        <p className="booking-clash" role="alert">
          {guide.full_name.split(' ')[0]} isn’t available on {clashes.slice(0, 4).map(formatCalendarDay).join(', ')}
          {clashes.length > 4 ? ` and ${clashes.length - 4} more day${clashes.length - 4 === 1 ? '' : 's'}` : ''}. Choose other dates, or
          message them to ask.
        </p>
      ) : (
        firstDay && lastDay && busy && days > 0 && <p className="booking-free">✓ Nothing booked or blocked on these days yet.</p>
      )}
      {busy && (
        <div className="booking-taken">
          <span>Already taken</span>
          {takenRanges.length === 0 ? (
            <p>No days booked or blocked in the next 6 months.</p>
          ) : (
            <ul>
              {takenRanges.slice(0, SHOWN_RANGES).map((range) => (
                <li key={range.first}>{formatRange(range.first, range.last)}</li>
              ))}
              {takenRanges.length > SHOWN_RANGES && <li>+{takenRanges.length - SHOWN_RANGES} more</li>}
            </ul>
          )}
        </div>
      )}
      <label className="booking-notes">
        <span>Message to {guide.full_name.split(' ')[0] || 'the guide'} <em>optional</em></span>
        <textarea
          rows={4}
          maxLength={2000}
          value={notes}
          onChange={(event) => setNotes(event.target.value)}
          placeholder="Where would you like to go, how many people, any pace or access needs?"
        />
      </label>
      {estimate !== null && (
        <div className="booking-estimate">
          <span>
            {formatRate(guide.daily_rate)} × {days} day{days === 1 ? '' : 's'}
          </span>
          <strong>${estimate.toFixed(2)}</strong>
        </div>
      )}
      {error && <p className="explore-error" role="alert">{error}</p>}
      <button type="submit" className="tourist-primary tourist-primary--block" disabled={submitting || clashes.length > 0}>
        {submitting ? 'Sending request…' : 'Request booking'}
      </button>
      <small className="booking-note">No payment now. The guide reviews your request and accepts or declines it.</small>
    </form>
  )
}

export function GuideProfilePage({ guideId, navigate, onRequireLogin }: GuideProfilePageProps) {
  const { user } = useAuth()
  const [guide, setGuide] = useState<Guide | null>(null)
  const [reviews, setReviews] = useState<GuideReview[]>([])
  const [destinations, setDestinations] = useState<DestinationSummary[]>([])
  const [error, setError] = useState('')
  const [booked, setBooked] = useState<Booking | null>(null)
  const from = new URLSearchParams(window.location.search).get('from')

  useEffect(() => {
    if (!user) return
    let active = true
    Promise.all([getGuide(guideId), getGuideReviews(guideId), listDestinations()])
      .then(([guideData, reviewData, destinationData]) => {
        if (!active) return
        setGuide(guideData)
        setReviews(reviewData.reviews)
        setDestinations(destinationData)
        document.title = `${guideData.full_name} · YatraOne`
      })
      .catch((loadError) => {
        if (!active) return
        setError(
          getApiErrorStatus(loadError) === 404
            ? 'This guide profile isn’t available.'
            : getApiErrorMessage(loadError, 'Could not load this guide.'),
        )
      })
    return () => {
      active = false
    }
  }, [guideId, user])

  const back = () => navigate(from ? `/explore/${from}#guides` : '/explore')

  if (!user) {
    return (
      <TouristShell navigate={navigate} onRequireLogin={onRequireLogin}>
        <div className="guides-locked guides-locked--page">
          <span aria-hidden="true">🔒</span>
          <div>
            <strong>Log in to view guide profiles</strong>
            <p>Guide profiles, reviews and booking requests are available to signed-in travelers.</p>
          </div>
          <button type="button" className="tourist-primary" onClick={onRequireLogin}>Log in or sign up</button>
        </div>
      </TouristShell>
    )
  }

  const destinationNames = (guide?.destinations ?? []).map(
    (slug) => destinations.find((destination) => destination.slug === slug) ?? { slug, name: slug },
  )
  const isTourist = user.role === 'TOURIST'
  const isOwnProfile = guide?.user_id === user.id

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin}>
      <nav className="explore-breadcrumb" aria-label="Breadcrumb">
        <button type="button" onClick={back}>← Back to guides</button>
      </nav>

      {error && (
        <div className="explore-empty explore-empty--page">
          <strong>{error}</strong>
          <button type="button" className="tourist-primary" onClick={() => navigate('/explore')}>Explore destinations</button>
        </div>
      )}
      {!guide && !error && <div className="destination-hero destination-hero--loading" />}

      {guide && (
        <section className="profile-layout">
          <div className="profile-main">
            <header className="profile-header">
              <span className="profile-avatar" aria-hidden="true">{initials(guide.full_name)}</span>
              <div>
                <h1>{guide.full_name}</h1>
                <p>
                  {CATEGORY_LABELS[guide.category]} · {guide.years_experience} year{guide.years_experience === 1 ? '' : 's'} of experience
                </p>
                <div className="profile-badges">
                  <RatingSummary guide={guide} />
                  <TrustBadge level={guide.trust_level} />
                </div>
                <div className="profile-plan">
                  <AddToTrip kind="guide" refId={guide.id} name={guide.full_name} />
                </div>
              </div>
            </header>

            <div className="profile-block">
              <h2>About</h2>
              <p className="profile-bio">{guide.bio}</p>
            </div>

            <div className="profile-block">
              <h2>Languages</h2>
              <div className="guide-card-languages">
                {guide.languages.length === 0 && <span className="language-chip language-chip--muted">Not listed yet</span>}
                {guide.languages.map((language) => <span key={language} className="language-chip">{language}</span>)}
              </div>
            </div>

            <div className="profile-block">
              <h2>Areas covered</h2>
              <div className="profile-areas">
                {destinationNames.length === 0 && <span className="language-chip language-chip--muted">Not listed yet</span>}
                {destinationNames.map((destination) => (
                  <button
                    type="button"
                    key={destination.slug}
                    className="explore-chip"
                    onClick={() => navigate(`/explore/${destination.slug}`)}
                  >
                    {destination.name}
                  </button>
                ))}
              </div>
            </div>

            <div className="profile-block">
              <h2>Reviews {reviews.length > 0 && <span className="profile-count">({reviews.length})</span>}</h2>
              {reviews.length === 0 ? (
                <p className="booking-note">No reviews yet. Reviews come only from travelers who completed a booking with this guide.</p>
              ) : (
                <ul className="review-list">
                  {reviews.map((review) => (
                    <li key={review.id}>
                      <span className="review-stars" aria-label={`${review.rating} out of 5`}>
                        {'★'.repeat(review.rating)}
                        <span>{'★'.repeat(5 - review.rating)}</span>
                      </span>
                      {review.comment ? <p>{review.comment}</p> : <p className="booking-note">No written comment.</p>}
                      <small>Completed booking · {formatDay(review.created_at)}</small>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          <aside className="profile-booking">
            <div className="profile-rate">
              {formatRate(guide.daily_rate) ? (
                <>
                  <strong>{formatRate(guide.daily_rate)}</strong> <span>per day</span>
                </>
              ) : (
                <span>Rate on request</span>
              )}
            </div>

            {booked ? (
              <div className="booking-success" role="status">
                <span aria-hidden="true">✓</span>
                <strong>Request sent to {guide.full_name.split(' ')[0]}</strong>
                <p>
                  {formatDay(booked.start_date)} – {formatLastDay(booked.end_date)}. You’ll see their answer in My trips.
                </p>
                <button type="button" className="tourist-primary tourist-primary--block" onClick={() => navigate('/trips')}>
                  Go to My trips
                </button>
              </div>
            ) : isOwnProfile ? (
              <p className="booking-note">This is your own profile.</p>
            ) : !isTourist ? (
              <p className="booking-note">Booking requests are made from traveler accounts. You’re signed in as a guide.</p>
            ) : (
              <>
                <h2>Request a booking</h2>
                <BookingForm guide={guide} onBooked={setBooked} />
              </>
            )}
            {isTourist && !isOwnProfile && (
              <div className="profile-message">
                <p>Have a question before you book?</p>
                <MessageButton providerId={guide.id} name={guide.full_name} />
              </div>
            )}
          </aside>
        </section>
      )}
    </TouristShell>
  )
}
