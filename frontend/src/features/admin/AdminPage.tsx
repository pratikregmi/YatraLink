import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { Logo } from '../../components/brand/Logo'
import { useAuth } from '../../lib/auth'
import { TouristShell } from '../explore/TouristShell'
import '../guide/guide.css'
import { getBlogSummary, getOverview, type AdminOverview, type BlogAdminSummary } from './api'
import { AdminActivity } from './AdminActivity'
import { AdminBlogs } from './AdminBlogs'
import { AdminBookings } from './AdminBookings'
import { AdminComments } from './AdminComments'
import { AdminMessages } from './AdminMessages'
import { AdminProviders } from './AdminProviders'
import { AdminRentals } from './AdminRentals'
import { AdminExperiences } from '../experiences/AdminExperiences'
import { listExperiencesForReview } from '../experiences/api'
import { AdminReviews } from './AdminReviews'
import { AdminUsers } from './AdminUsers'

type AdminPageProps = {
  navigate: (path: string) => void
}

type Tab = 'guides' | 'users' | 'bookings' | 'experiences' | 'rentals' | 'reviews' | 'stories' | 'comments' | 'messages' | 'activity'

function AdminLoginScreen({ navigate }: { navigate: (path: string) => void }) {
  const { user, login, logout } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await login({ email: email.trim(), password, role: 'ADMIN' })
    } catch (loginError) {
      setError(getApiErrorMessage(loginError, 'Could not log in.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="admin-auth">
      <aside className="admin-auth-brand">
        <Logo tone="light" onClick={() => navigate('/')} />
        <div>
          <span className="admin-auth-badge">Staff only</span>
          <h2>Operations console</h2>
          <ul>
            <li>Review new guides before travelers can see them</li>
            <li>Approve verification checks that set trust levels</li>
            <li>Manage accounts, bookings and vehicle rentals</li>
            <li>Moderate reviews, stories and comments</li>
          </ul>
        </div>
        <small>Every staff action is recorded in the activity log.</small>
      </aside>

      <main className="admin-auth-main">
        <div className="admin-auth-card">
          <span className="explore-eyebrow">Administrator</span>
          <h1>Sign in to the console</h1>

          {user ? (
            <div className="admin-auth-switch">
              <p>
                You’re signed in as <strong>{user.email}</strong>, which isn’t an administrator account.
              </p>
              <button type="button" className="tourist-primary tourist-primary--block" onClick={() => void logout()}>
                Log out and use an admin account
              </button>
            </div>
          ) : (
            <form className="admin-auth-form" onSubmit={(event) => void handleSubmit(event)}>
              <label>
                <span>Email</span>
                <input
                  type="email"
                  autoComplete="username"
                  autoFocus
                  placeholder="you@example.com"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  required
                />
              </label>
              <label>
                <span>Password</span>
                <span className="admin-auth-password">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    autoComplete="current-password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    required
                  />
                  <button type="button" onClick={() => setShowPassword((current) => !current)} aria-pressed={showPassword}>
                    {showPassword ? 'Hide' : 'Show'}
                  </button>
                </span>
              </label>
              {error && <p className="explore-error" role="alert">{error}</p>}
              <button type="submit" className="tourist-primary tourist-primary--block" disabled={busy}>
                {busy ? 'Signing in…' : 'Sign in'}
              </button>
            </form>
          )}

          <button type="button" className="tourist-link-button admin-auth-back" onClick={() => navigate('/')}>
            ← Back to YatraOne
          </button>
        </div>
      </main>
    </div>
  )
}

function count(record: Record<string, number>, key: string) {
  return record[key] ?? 0
}

export function AdminPage({ navigate }: AdminPageProps) {
  const { user, loading } = useAuth()
  const [overview, setOverview] = useState<AdminOverview | null>(null)
  const [blogSummary, setBlogSummary] = useState<BlogAdminSummary | null>(null)
  const [experiencesWaiting, setExperiencesWaiting] = useState(0)
  const [tab, setTab] = useState<Tab>('guides')
  const isAdmin = user?.role === 'ADMIN'

  const refresh = useCallback(() => {
    getOverview().then(setOverview).catch(() => undefined)
    getBlogSummary().then(setBlogSummary).catch(() => undefined)
    listExperiencesForReview()
      .then((items) => setExperiencesWaiting(items.length))
      .catch(() => undefined)
  }, [])

  useEffect(() => {
    if (isAdmin) refresh()
  }, [isAdmin, refresh])

  useEffect(() => {
    document.title = 'Admin · YatraOne'
  }, [])

  if (loading) return null

  if (!user || !isAdmin) {
    return <AdminLoginScreen navigate={navigate} />
  }

  const pendingGuides = overview ? count(overview.providers_by_status, 'pending') : 0
  const pendingStorytellers = blogSummary ? count(blogSummary.bloggers_by_status, 'pending') : 0
  const waitingStories = blogSummary?.waiting_posts ?? 0
  const storiesWaiting = pendingStorytellers + waitingStories
  const openRentals = overview ? count(overview.rentals_by_status, 'requested') + count(overview.rentals_by_status, 'accepted') : 0

  return (
    <TouristShell navigate={navigate} onRequireLogin={() => undefined} active="admin">
      <section className="dashboard-header">
        <div>
          <span className="explore-eyebrow">Admin console</span>
          <h1>YatraOne operations</h1>
          <p>Review guides and storytellers, follow bookings and rentals, and moderate reviews, stories and comments.</p>
        </div>
      </section>

      {overview && (
        <div className="dashboard-stats">
          <div>
            <strong>{pendingGuides}</strong>
            <span>guides waiting for review</span>
          </div>
          <div>
            <strong>{overview.pending_verifications}</strong>
            <span>checks waiting for review</span>
          </div>
          <div>
            <strong>{count(overview.providers_by_status, 'approved')}</strong>
            <span>live guides</span>
          </div>
          <div>
            <strong>{count(overview.users_by_role, 'TOURIST')}</strong>
            <span>tourist accounts</span>
          </div>
          <div>
            <strong>{count(overview.bookings_by_status, 'requested') + count(overview.bookings_by_status, 'accepted')}</strong>
            <span>open bookings</span>
          </div>
          <div>
            <strong>{count(overview.bookings_by_status, 'completed')}</strong>
            <span>completed bookings</span>
          </div>
          <div>
            <strong>{overview.reviews_total}</strong>
            <span>reviews ({overview.reviews_hidden} hidden)</span>
          </div>
          <div>
            <strong>{overview.unverified_emails}</strong>
            <span>emails not confirmed</span>
          </div>
          <div>
            <strong>{overview.vehicles_listed}</strong>
            <span>vehicles listed ({overview.vehicles_total} added)</span>
          </div>
          <div>
            <strong>{openRentals}</strong>
            <span>open rental requests</span>
          </div>
          <div>
            <strong>{overview.story_comments}</strong>
            <span>story comments ({overview.story_comments_removed} removed)</span>
          </div>
          <div>
            <strong>{overview.story_likes}</strong>
            <span>story likes</span>
          </div>
          {blogSummary && (
            <>
              <div>
                <strong>{pendingStorytellers}</strong>
                <span>storytellers waiting for approval</span>
              </div>
              <div>
                <strong>{waitingStories}</strong>
                <span>stories waiting for review</span>
              </div>
              <div>
                <strong>{blogSummary.published_posts}</strong>
                <span>public stories ({blogSummary.hidden_posts} hidden)</span>
              </div>
            </>
          )}
        </div>
      )}

      <nav className="dashboard-tabs" aria-label="Admin sections">
        {(
          [
            ['guides', `Guides${pendingGuides ? ` (${pendingGuides} waiting)` : ''}`],
            ['users', 'Accounts'],
            ['bookings', 'Bookings'],
            ['experiences', `Experiences${experiencesWaiting ? ` (${experiencesWaiting} waiting)` : ''}`],
            ['rentals', `Rentals${openRentals ? ` (${openRentals} open)` : ''}`],
            ['reviews', 'Reviews'],
            ['stories', `Stories${storiesWaiting ? ` (${storiesWaiting} waiting)` : ''}`],
            ['comments', 'Comments'],
            ['messages', 'Reported messages'],
            ['activity', 'Activity'],
          ] as Array<[Tab, string]>
        ).map(([value, label]) => (
          <button type="button" key={value} className={tab === value ? 'is-active' : ''} onClick={() => setTab(value)}>
            {label}
          </button>
        ))}
      </nav>

      {tab === 'guides' && <AdminProviders onChanged={refresh} />}
      {tab === 'users' && <AdminUsers />}
      {tab === 'bookings' && <AdminBookings />}
      {tab === 'experiences' && <AdminExperiences navigate={navigate} onChanged={refresh} />}
      {tab === 'rentals' && <AdminRentals onChanged={refresh} />}
      {tab === 'reviews' && <AdminReviews onChanged={refresh} />}
      {tab === 'stories' && <AdminBlogs navigate={navigate} onChanged={refresh} />}
      {tab === 'comments' && <AdminComments navigate={navigate} onChanged={refresh} />}
      {tab === 'messages' && <AdminMessages onChanged={refresh} />}
      {tab === 'activity' && <AdminActivity />}
    </TouristShell>
  )
}
