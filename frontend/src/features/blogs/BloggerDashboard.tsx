import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { TouristShell } from '../explore/TouristShell'
import {
  canWriteStories,
  deleteMyPost,
  getMyBloggerProfile,
  listMyPosts,
  storyNeedsReview,
  takeSentNotice,
  updateMyBloggerProfile,
  type BloggerProfile,
  type MyBlogPost,
} from './api'
import { coverFor, storyDate } from './media'
import '../guide/guide.css'
import './blogs.css'

type BloggerDashboardProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

const STATUS_COPY: Record<BloggerProfile['status'], { title: string; text: string; tone: string }> = {
  pending: {
    title: 'Waiting for admin approval',
    text: 'Thanks for joining! An admin reviews every new storyteller. You’ll get an email once you can publish. Meanwhile, set up your profile below.',
    tone: 'pending',
  },
  approved: {
    title: 'You can publish stories',
    text: 'Write about places you visited, add photos and short videos, and save drafts until you’re ready.',
    tone: 'approved',
  },
  rejected: {
    title: 'Your account was not approved',
    text: 'Your storyteller account was not approved for publishing. Contact YatraOne support if you think this is a mistake.',
    tone: 'bad',
  },
  suspended: {
    title: 'Publishing is paused',
    text: 'Your stories are hidden from the public for now. Contact YatraOne support for details.',
    tone: 'bad',
  },
}

const POST_STATUS: Record<MyBlogPost['status'], { label: string; pill: string }> = {
  draft: { label: 'Draft', pill: '' },
  pending: { label: 'Waiting for review', pill: ' admin-pill--warn' },
  published: { label: 'Published', pill: ' admin-pill--ok' },
  rejected: { label: 'Changes needed', pill: ' admin-pill--bad' },
}

const REVIEW_STEPS = [
  { title: 'Write it', text: 'Tell other travelers what it was like. Add your own photos or a short video.' },
  { title: 'Send for review', text: 'An admin reads every story from travelers and local guides before it goes live.' },
  { title: 'Published', text: 'We email you when it’s live, or tell you what to change if it needs another look.' },
]

function isTraveler(role: string) {
  return role === 'TOURIST'
}

export function BloggerDashboard({ navigate, onRequireLogin }: BloggerDashboardProps) {
  const { user } = useAuth()
  const [profile, setProfile] = useState<BloggerProfile | null>(null)
  const [posts, setPosts] = useState<MyBlogPost[] | null>(null)
  const [error, setError] = useState('')
  const [bio, setBio] = useState('')
  const [homeBase, setHomeBase] = useState('')
  const [saving, setSaving] = useState(false)
  const [saved, setSaved] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState<number | null>(null)
  const [sentTitle] = useState(takeSentNotice)
  const isBlogger = user?.role === 'BLOGGER'
  const reviewed = storyNeedsReview(user?.role)

  const load = useCallback(() => {
    if (reviewed) {
      listMyPosts()
        .then(setPosts)
        .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load your stories.')))
      return
    }
    Promise.all([getMyBloggerProfile(), listMyPosts()])
      .then(([profileData, postData]) => {
        setProfile(profileData)
        setBio(profileData.bio ?? '')
        setHomeBase(profileData.home_base ?? '')
        setPosts(postData)
      })
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load your stories.')))
  }, [reviewed])

  useEffect(() => {
    document.title = 'My stories · YatraOne'
    if (canWriteStories(user?.role)) load()
  }, [user?.role, load])

  if (!user) {
    return (
      <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="blogger">
        <div className="explore-empty explore-empty--page">
          <strong>Share the story of your trip</strong>
          <p>Travelers, local guides and storytellers can write about Nepal, with photos and videos. Log in to start.</p>
          <button type="button" className="tourist-primary" onClick={onRequireLogin}>Log in</button>
          <button type="button" className="tourist-link-button" onClick={() => navigate('/login')}>Guide or storyteller? Choose your account type</button>
        </div>
      </TouristShell>
    )
  }

  if (!isBlogger && !reviewed) {
    return (
      <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="blogger">
        <div className="explore-empty explore-empty--page">
          <strong>Stories are written from traveler, local guide or storyteller accounts</strong>
          <p>You’re signed in with an account type that doesn’t write stories.</p>
          <button type="button" className="tourist-primary" onClick={() => navigate('/blogs')}>Read stories</button>
        </div>
      </TouristShell>
    )
  }

  const saveProfile = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    setSaved(false)
    setError('')
    try {
      const updated = await updateMyBloggerProfile({ bio: bio.trim() || null, home_base: homeBase.trim() || null })
      setProfile(updated)
      setSaved(true)
    } catch (saveError) {
      setError(getApiErrorMessage(saveError, 'Could not save your profile.'))
    } finally {
      setSaving(false)
    }
  }

  const removePost = async (post: MyBlogPost) => {
    try {
      await deleteMyPost(post.id)
      setConfirmDelete(null)
      setPosts((current) => current?.filter((item) => item.id !== post.id) ?? null)
    } catch (deleteError) {
      setError(getApiErrorMessage(deleteError, 'Could not delete this story.'))
    }
  }

  const status = profile ? STATUS_COPY[profile.status] : null
  const canWrite = reviewed || profile?.status === 'approved'
  const count = (state: MyBlogPost['status']) => posts?.filter((post) => post.status === state).length ?? 0
  const drafts = count('draft')
  const tally = [
    `${count('published')} published`,
    reviewed && count('pending') ? `${count('pending')} waiting` : '',
    reviewed && count('rejected') ? `${count('rejected')} need changes` : '',
    `${drafts} ${drafts === 1 ? 'draft' : 'drafts'}`,
  ].filter(Boolean).join(' · ')
  const ready = reviewed ? posts !== null : profile !== null

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="blogger">
      <section className="dashboard-header">
        <div>
          <span className="explore-eyebrow">{reviewed ? (isTraveler(user.role) ? 'Traveler' : 'Local guide') : 'Storyteller'}</span>
          <h1>Your stories</h1>
          <p>Share the places you loved, with photos and videos, for travelers planning their own trip.</p>
        </div>
        {canWrite && (
          <button type="button" className="tourist-primary" onClick={() => navigate('/blogger/new')}>
            + Write a story
          </button>
        )}
      </section>

      {error && <p className="explore-error" role="alert">{error}</p>}

      {sentTitle && (
        <div className="blogger-status blogger-status--pending" role="status">
          <strong>Sent for review: “{sentTitle}”</strong>
          <p>An admin will read it soon. We’ll email you when it’s published or if it needs changes.</p>
        </div>
      )}

      {status && (
        <div className={`blogger-status blogger-status--${status.tone}`} role="status">
          <strong>{status.title}</strong>
          <p>{status.text}</p>
        </div>
      )}

      {!ready && !error && <div className="explore-skeleton-grid"><span /><span /></div>}

      {ready && (
        <div className="blogger-layout">
          <section className="blogger-posts">
            <div className="blogger-section-head">
              <h2>My stories</h2>
              <span>{tally}</span>
            </div>

            {posts && posts.length === 0 && (
              <div className="explore-empty">
                <strong>No stories yet.</strong>
                <p>{canWrite ? 'Your first story could help someone plan their trip.' : 'You can start writing once your account is approved.'}</p>
                {canWrite && (
                  <button type="button" className="tourist-primary" onClick={() => navigate('/blogger/new')}>Write your first story</button>
                )}
              </div>
            )}

            {posts?.map((post) => {
              const cover = coverFor(post)
              return (
                <article key={post.id} className="blogger-post-row">
                  <div className="blogger-post-thumb">
                    {cover ? <img src={cover.src} alt="" loading="lazy" /> : <span aria-hidden="true">✍️</span>}
                  </div>
                  <div className="blogger-post-info">
                    <div className="blogger-post-tags">
                      <span className={`admin-pill${POST_STATUS[post.status].pill}`}>{POST_STATUS[post.status].label}</span>
                      {post.is_hidden && <span className="admin-pill admin-pill--bad">hidden by admin</span>}
                      {post.is_sample && <span className="admin-pill">sample</span>}
                    </div>
                    <h3>{post.title}</h3>
                    <span className="blogger-post-meta">
                      {post.destination_name ?? 'No destination'} · {post.status === 'pending' && post.submitted_at ? `sent ${storyDate(post.submitted_at)}` : `updated ${storyDate(post.updated_at)}`} · {post.media.length} photos/videos
                    </span>
                    {post.status === 'rejected' && post.review_note && (
                      <div className="story-review-note" role="note">
                        <span>Note from the reviewer</span>
                        <p>{post.review_note}</p>
                      </div>
                    )}
                  </div>
                  <div className="blogger-post-actions">
                    {post.status === 'published' && !post.is_hidden && (
                      <button type="button" className="tourist-link-button" onClick={() => navigate(`/blogs/${post.slug}`)}>View</button>
                    )}
                    {canWrite && (
                      <button type="button" className="tourist-link-button" onClick={() => navigate(`/blogger/posts/${post.id}`)}>Edit</button>
                    )}
                    {confirmDelete === post.id ? (
                      <span className="blogger-confirm">
                        Delete for good?
                        <button type="button" className="tourist-link-button tourist-link-button--danger" onClick={() => void removePost(post)}>Yes, delete</button>
                        <button type="button" className="tourist-link-button" onClick={() => setConfirmDelete(null)}>Cancel</button>
                      </span>
                    ) : (
                      <button type="button" className="tourist-link-button tourist-link-button--danger" onClick={() => setConfirmDelete(post.id)}>Delete</button>
                    )}
                  </div>
                </article>
              )
            })}
          </section>

          {reviewed ? (
            <aside className="blogger-profile-card story-steps">
              <h2>How stories go live</h2>
              <ol>
                {REVIEW_STEPS.map((step) => (
                  <li key={step.title}>
                    <strong>{step.title}</strong>
                    <p>{step.text}</p>
                  </li>
                ))}
              </ol>
              <p className="blogger-profile-hint">Your name is shown on your stories. Only share photos and videos you took yourself.</p>
            </aside>
          ) : profile && (
          <aside className="blogger-profile-card">
            <h2>Public profile</h2>
            <p className="blogger-profile-hint">Shown on your stories and your storyteller page.</p>
            <form onSubmit={saveProfile} className="blogger-form">
              <label>
                <span>Name</span>
                <input value={profile.full_name} disabled />
              </label>
              <label>
                <span>Where you’re from <small>(optional)</small></span>
                <input value={homeBase} maxLength={120} placeholder="e.g. Lyon, France" onChange={(event) => { setHomeBase(event.target.value); setSaved(false) }} />
              </label>
              <label>
                <span>About you <small>(optional)</small></span>
                <textarea value={bio} maxLength={1000} rows={5} placeholder="A line or two about how you like to travel." onChange={(event) => { setBio(event.target.value); setSaved(false) }} />
              </label>
              <button type="submit" className="tourist-primary tourist-primary--block" disabled={saving}>
                {saving ? 'Saving…' : 'Save profile'}
              </button>
              {saved && <p className="blogger-saved" role="status">Profile saved.</p>}
            </form>
            {profile.status === 'approved' && profile.published_count > 0 && (
              <button type="button" className="tourist-link-button" onClick={() => navigate(`/blogs/authors/${profile.user_id}`)}>
                See your public page →
              </button>
            )}
          </aside>
          )}
        </div>
      )}
    </TouristShell>
  )
}
