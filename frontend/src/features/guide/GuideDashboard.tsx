import { useCallback, useEffect, useState } from 'react'

import { getApiErrorMessage, getApiErrorStatus } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { getGuideReviews, type Booking, type Guide, type GuideReview } from '../explore/api'
import { RatingSummary, TrustBadge } from '../explore/GuideCard'
import { CATEGORY_LABELS, formatDay, formatRate, initials } from '../explore/labels'
import { TouristShell } from '../explore/TouristShell'
import { getMyGuideProfile, listGuideBookings } from './api'
import { GuideAvailability } from './GuideAvailability'
import { GuideProfileForm } from './GuideProfileForm'
import { GuideRequests } from './GuideRequests'
import { GuideVerifications } from './GuideVerifications'
import { GuideVehicles } from '../rentals/GuideVehicles'
import { GuideExperiences } from '../experiences/GuideExperiences'
import { useUnreadMessages } from '../messages/api'
import './guide.css'

type GuideDashboardProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

type Tab = 'requests' | 'experiences' | 'vehicles' | 'profile' | 'verification' | 'availability' | 'reviews'

const STATUS_BANNERS: Record<string, { tone: string; title: string; text: string }> = {
  pending: {
    tone: 'pending',
    title: 'Your profile is waiting for review',
    text: 'The YatraOne team reviews every guide before travelers can see them. You’ll get an email when it’s approved.',
  },
  approved: {
    tone: 'approved',
    title: 'Your profile is live',
    text: 'Travelers can find you in the places you cover and send booking requests.',
  },
  rejected: {
    tone: 'rejected',
    title: 'Your profile needs changes',
    text: 'Update your profile and save it; it goes back for review automatically.',
  },
  suspended: {
    tone: 'rejected',
    title: 'Your profile is paused',
    text: 'Travelers can’t see you right now. Contact YatraOne support for details.',
  },
}

const PLACEHOLDER_BIO = 'Profile pending completion.'

export function GuideDashboard({ navigate, onRequireLogin }: GuideDashboardProps) {
  const { user } = useAuth()
  const [profile, setProfile] = useState<Guide | null>(null)
  const [missing, setMissing] = useState(false)
  const [bookings, setBookings] = useState<Booking[]>([])
  const [reviews, setReviews] = useState<GuideReview[]>([])
  const [error, setError] = useState('')
  const [tab, setTab] = useState<Tab>('requests')
  const unread = useUnreadMessages(user?.role)

  const load = useCallback(() => {
    getMyGuideProfile()
      .then((data) => {
        setProfile(data)
        setMissing(false)
        return Promise.all([listGuideBookings(), getGuideReviews(data.id)]).then(([bookingData, reviewData]) => {
          setBookings(bookingData)
          setReviews(reviewData.reviews)
        })
      })
      .catch((loadError) => {
        if (getApiErrorStatus(loadError) === 404) setMissing(true)
        else setError(getApiErrorMessage(loadError, 'Could not load your dashboard.'))
      })
  }, [])

  const isGuide = user?.role === 'LOCAL_GUIDE' || user?.role === 'PROVIDER'
  useEffect(() => {
    // Other account types see a short note instead; they have no guide profile to load.
    if (isGuide) load()
  }, [isGuide, load])

  if (!user) {
    return (
      <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="guide">
        <div className="guides-locked guides-locked--page">
          <span aria-hidden="true">🔒</span>
          <div>
            <strong>Log in to your guide dashboard</strong>
          </div>
          <button type="button" className="tourist-primary" onClick={() => navigate('/guide/login')}>Guide log in</button>
        </div>
      </TouristShell>
    )
  }

  if (user.role !== 'LOCAL_GUIDE' && user.role !== 'PROVIDER') {
    return (
      <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="guide">
        <div className="explore-empty explore-empty--page">
          <strong>The guide dashboard is for local guide accounts.</strong>
          <button type="button" className="tourist-primary" onClick={() => navigate('/explore')}>Explore Nepal</button>
        </div>
      </TouristShell>
    )
  }

  const incomplete = missing || profile?.bio === PLACEHOLDER_BIO
  const newRequests = bookings.filter((booking) => booking.status === 'requested').length
  const banner = profile ? STATUS_BANNERS[profile.status] : undefined

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="guide">
      {error && <p className="explore-error" role="alert">{error}</p>}

      {incomplete && (
        <section className="dashboard-welcome">
          <span className="explore-eyebrow">Welcome, {user.full_name.split(' ')[0]}</span>
          <h1>Finish your guide profile</h1>
          <p>Tell travelers what you offer, the languages you speak and the places you cover. Then the team reviews it.</p>
          <button type="button" className="tourist-primary tourist-primary--light" onClick={() => navigate('/provider/onboarding')}>
            Complete my profile →
          </button>
        </section>
      )}

      {!incomplete && !profile && !error && <div className="destination-hero destination-hero--loading" />}

      {!incomplete && profile && (
        <>
          <section className="dashboard-header">
            <span className="profile-avatar" aria-hidden="true">{initials(profile.full_name)}</span>
            <div>
              <span className="explore-eyebrow">Guide dashboard</span>
              <h1>{profile.full_name}</h1>
              <p>
                {CATEGORY_LABELS[profile.category]} · {profile.years_experience} yrs ·{' '}
                {formatRate(profile.daily_rate) ? `${formatRate(profile.daily_rate)}/day` : 'No rate set'} · {profile.languages.join(', ')}
              </p>
              <div className="profile-badges">
                <RatingSummary guide={profile} />
                <TrustBadge level={profile.trust_level} />
              </div>
            </div>
            <div className="dashboard-header-links">
              <button type="button" className="tourist-link-button" onClick={() => navigate('/messages')}>
                💬 Messages{unread ? ` (${unread} new)` : ''}
              </button>
              <button type="button" className="tourist-link-button" onClick={() => navigate('/blogger')}>
                ✍️ My stories
              </button>
              {profile.status === 'approved' && (
                <button type="button" className="tourist-link-button" onClick={() => navigate(`/guides/${profile.id}`)}>
                  View public profile →
                </button>
              )}
            </div>
          </section>

          {banner && (
            <div className={`dashboard-banner dashboard-banner--${banner.tone}`} role="status">
              <strong>{banner.title}</strong>
              <span>{banner.text}</span>
            </div>
          )}

          <div className="dashboard-stats">
            <div><strong>{newRequests}</strong><span>new requests</span></div>
            <div><strong>{bookings.filter((booking) => booking.status === 'accepted').length}</strong><span>confirmed</span></div>
            <div><strong>{bookings.filter((booking) => booking.status === 'completed').length}</strong><span>completed</span></div>
            <div><strong>{reviews.length}</strong><span>reviews</span></div>
          </div>

          <nav className="dashboard-tabs" aria-label="Dashboard sections">
            {(
              [
                ['requests', `Requests${newRequests ? ` (${newRequests})` : ''}`],
                ['experiences', 'Experiences'],
                ['vehicles', 'Vehicles for rent'],
                ['profile', 'Edit profile'],
                ['verification', 'Verification'],
                ['availability', 'Calendar'],
                ['reviews', 'Reviews'],
              ] as Array<[Tab, string]>
            ).map(([value, label]) => (
              <button type="button" key={value} className={tab === value ? 'is-active' : ''} onClick={() => setTab(value)}>
                {label}
              </button>
            ))}
          </nav>

          {tab === 'requests' && <GuideRequests bookings={bookings} onChanged={load} />}
          {tab === 'experiences' && <GuideExperiences approved={profile.status === 'approved'} />}
          {tab === 'vehicles' && <GuideVehicles approved={profile.status === 'approved'} />}
          {tab === 'profile' && <GuideProfileForm profile={profile} onSaved={setProfile} />}
          {tab === 'verification' && <GuideVerifications onChanged={load} />}
          {tab === 'availability' && <GuideAvailability bookings={bookings} onOpenRequests={() => setTab('requests')} />}
          {tab === 'reviews' && (
            <div className="dashboard-panel">
              {reviews.length === 0 ? (
                <p className="booking-note">No reviews yet. Travelers can review you after a completed booking.</p>
              ) : (
                <ul className="review-list">
                  {reviews.map((review) => (
                    <li key={review.id}>
                      <span className="review-stars" aria-label={`${review.rating} out of 5`}>
                        {'★'.repeat(review.rating)}
                        <span>{'★'.repeat(5 - review.rating)}</span>
                      </span>
                      {review.comment ? <p>{review.comment}</p> : <p className="booking-note">No written comment.</p>}
                      <small>{formatDay(review.created_at)}</small>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </>
      )}
    </TouristShell>
  )
}
