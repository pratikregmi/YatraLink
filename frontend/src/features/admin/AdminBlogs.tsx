import { useCallback, useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { BlogBody } from '../blogs/BlogBody'
import { WRITER_LABEL } from '../blogs/api'
import { formatDay } from '../explore/labels'
import '../blogs/blogs.css'
import {
  listAdminBloggers,
  listAdminBlogPosts,
  listStoriesForReview,
  reviewBlogger,
  reviewStory,
  setBlogPostHidden,
  type AdminBlogger,
  type AdminBlogPost,
  type BloggerStatus,
  type StoryForReview,
} from './api'

const STATUS_PILL: Record<BloggerStatus, string> = {
  pending: 'admin-pill admin-pill--warn',
  approved: 'admin-pill admin-pill--ok',
  rejected: 'admin-pill admin-pill--bad',
  suspended: 'admin-pill admin-pill--bad',
}

const ORDER: Record<BloggerStatus, number> = { pending: 0, approved: 1, suspended: 2, rejected: 3 }

type View = 'review' | 'storytellers' | 'stories'

const MAX_NOTE = 500

type ReviewCardProps = {
  story: StoryForReview
  onDone: (message: string) => void
}

/** One waiting story: the full text and media, then publish it or send it back with a note. */
function StoryReviewCard({ story, onDone }: ReviewCardProps) {
  const [mode, setMode] = useState<'idle' | 'sendBack'>('idle')
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const writer = story.author ? WRITER_LABEL[story.author.writer_type] : 'Writer'

  const decide = async (decision: 'approve' | 'reject') => {
    if (decision === 'reject' && !note.trim()) {
      setError('Tell the writer what to change.')
      return
    }
    setBusy(true)
    setError('')
    try {
      await reviewStory(story.id, decision, decision === 'reject' ? note.trim() : null)
      onDone(decision === 'approve' ? `Published “${story.title}”.` : `Sent “${story.title}” back to ${story.author?.full_name ?? 'the writer'}.`)
    } catch (reviewError) {
      setError(getApiErrorMessage(reviewError, 'Could not save your decision.'))
      setBusy(false)
    }
  }

  return (
    <article className="admin-card story-review-card">
      <div className="admin-card-top">
        <div>
          <h3>{story.title}</h3>
          <span className="admin-card-meta">
            {writer} {story.author?.full_name ?? 'unknown'} ({story.author_email ?? 'no email'})
            {story.destination_name ? ` · ${story.place_name ?? story.destination_name}` : ''}
            {story.submitted_at ? ` · sent ${formatDay(story.submitted_at)}` : ''}
          </span>
        </div>
        <div className="admin-pills">
          {story.was_published_before && <span className="admin-pill admin-pill--warn">edit of a live story</span>}
          <span className="admin-pill">{story.media.length} {story.media.length === 1 ? 'photo or video' : 'photos and videos'}</span>
        </div>
      </div>

      <div className="story-review-body">
        <BlogBody body={story.body} />
      </div>

      {story.media.length > 0 && (
        <ul className="story-review-media" aria-label="Attached photos and videos">
          {story.media.map((item) => (
            <li key={item.id}>
              {item.kind === 'image' ? (
                <a href={item.url} target="_blank" rel="noreferrer"><img src={item.url} alt={item.caption ?? ''} loading="lazy" /></a>
              ) : (
                <video src={item.url} controls preload="metadata" />
              )}
            </li>
          ))}
        </ul>
      )}

      {mode === 'sendBack' && (
        <label className="story-review-field">
          <span>What should the writer change?</span>
          <textarea
            value={note}
            rows={3}
            maxLength={MAX_NOTE}
            autoFocus
            placeholder="e.g. Please remove the phone number, and say which trail you took."
            onChange={(event) => {
              setNote(event.target.value)
              setError('')
            }}
          />
          <small>{note.length}/{MAX_NOTE}. The writer sees this note and gets it by email.</small>
        </label>
      )}

      {error && <p className="explore-error" role="alert">{error}</p>}

      <div className="admin-actions">
        {mode === 'idle' ? (
          <>
            <button type="button" className="tourist-primary" disabled={busy} onClick={() => void decide('approve')}>
              {busy ? 'Saving…' : 'Approve and publish'}
            </button>
            <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={busy} onClick={() => setMode('sendBack')}>
              Send back for changes
            </button>
          </>
        ) : (
          <>
            <button type="button" className="tourist-primary" disabled={busy} onClick={() => void decide('reject')}>
              {busy ? 'Sending…' : 'Send back with note'}
            </button>
            <button type="button" className="tourist-link-button" disabled={busy} onClick={() => { setMode('idle'); setError('') }}>
              Cancel
            </button>
          </>
        )}
      </div>
    </article>
  )
}

export function AdminBlogs({ navigate, onChanged }: { navigate: (path: string) => void; onChanged: () => void }) {
  const [view, setView] = useState<View>('review')
  const [queue, setQueue] = useState<StoryForReview[] | null>(null)
  const [notice, setNotice] = useState('')
  const [bloggers, setBloggers] = useState<AdminBlogger[] | null>(null)
  const [posts, setPosts] = useState<AdminBlogPost[] | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<string | null>(null)

  const load = useCallback(() => {
    listStoriesForReview()
      .then(setQueue)
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load stories waiting for review.')))
    listAdminBloggers()
      .then((data) => setBloggers([...data].sort((a, b) => ORDER[a.status] - ORDER[b.status])))
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load storytellers.')))
    listAdminBlogPosts()
      .then(setPosts)
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load stories.')))
  }, [])

  useEffect(load, [load])

  const review = async (blogger: AdminBlogger, status: BloggerStatus) => {
    setBusy(`user-${blogger.user_id}`)
    setError('')
    try {
      await reviewBlogger(blogger.user_id, status)
      load()
      onChanged()
    } catch (reviewError) {
      setError(getApiErrorMessage(reviewError, 'Could not update this storyteller.'))
    } finally {
      setBusy(null)
    }
  }

  const toggle = async (post: AdminBlogPost) => {
    setBusy(`post-${post.id}`)
    setError('')
    try {
      await setBlogPostHidden(post.id, !post.is_hidden)
      load()
      onChanged()
    } catch (toggleError) {
      setError(getApiErrorMessage(toggleError, 'Could not update this story.'))
    } finally {
      setBusy(null)
    }
  }

  const pending = bloggers?.filter((item) => item.status === 'pending').length ?? 0

  const reviewed = (message: string) => {
    setNotice(message)
    load()
    onChanged()
  }

  return (
    <div className="dashboard-panel">
      <div className="admin-subtabs" role="tablist" aria-label="Stories admin">
        <button type="button" role="tab" aria-selected={view === 'review'} className={view === 'review' ? 'is-active' : ''} onClick={() => setView('review')}>
          Waiting for review{queue?.length ? ` (${queue.length})` : ''}
        </button>
        <button type="button" role="tab" aria-selected={view === 'storytellers'} className={view === 'storytellers' ? 'is-active' : ''} onClick={() => setView('storytellers')}>
          Storytellers{pending ? ` (${pending} waiting)` : ''}
        </button>
        <button type="button" role="tab" aria-selected={view === 'stories'} className={view === 'stories' ? 'is-active' : ''} onClick={() => setView('stories')}>
          Published stories{posts ? ` (${posts.length})` : ''}
        </button>
      </div>

      {error && <p className="explore-error" role="alert">{error}</p>}

      {view === 'review' && (
        <>
          <p className="booking-note">
            Travelers and local guides can write stories. Nothing they write is public until you approve it here.
            Edits to a live story come back here too.
          </p>
          {notice && <p className="story-review-notice" role="status">{notice}</p>}
          {queue && queue.length === 0 && (
            <div className="explore-empty">
              <strong>No stories waiting.</strong>
              <p>New stories from travelers and local guides will show up here.</p>
            </div>
          )}
          {queue?.map((story) => <StoryReviewCard key={`${story.id}-${story.submitted_at}`} story={story} onDone={reviewed} />)}
        </>
      )}

      {view === 'storytellers' && (
        <>
          {bloggers && bloggers.length === 0 && (
            <div className="explore-empty">
              <strong>No storytellers yet.</strong>
              <p>People who sign up as a storyteller appear here for approval.</p>
            </div>
          )}
          {bloggers?.map((blogger) => (
            <article className="admin-card" key={blogger.user_id}>
              <div className="admin-card-top">
                <div>
                  <h3>{blogger.full_name}</h3>
                  <span className="admin-card-meta">
                    {blogger.email} · joined {formatDay(blogger.created_at)}
                    {blogger.home_base ? ` · ${blogger.home_base}` : ''}
                  </span>
                </div>
                <div className="admin-pills">
                  {blogger.is_sample && <span className="admin-pill">sample account</span>}
                  {!blogger.email_verified && <span className="admin-pill admin-pill--warn">email not confirmed</span>}
                  <span className={STATUS_PILL[blogger.status]}>{blogger.status}</span>
                </div>
              </div>
              {blogger.bio ? <p>{blogger.bio}</p> : <p className="booking-note">No bio yet.</p>}
              <p className="admin-card-meta">
                {blogger.published_count} published · {blogger.draft_count} drafts
                {blogger.reviewed_at ? ` · last reviewed ${formatDay(blogger.reviewed_at)}` : ''}
              </p>
              <div className="admin-actions">
                {blogger.status !== 'approved' && (
                  <button type="button" className="tourist-primary" disabled={busy === `user-${blogger.user_id}`} onClick={() => void review(blogger, 'approved')}>
                    Approve
                  </button>
                )}
                {blogger.status === 'pending' && (
                  <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={busy === `user-${blogger.user_id}`} onClick={() => void review(blogger, 'rejected')}>
                    Reject
                  </button>
                )}
                {blogger.status === 'approved' && (
                  <>
                    {blogger.published_count > 0 && (
                      <button type="button" className="tourist-link-button" onClick={() => navigate(`/blogs/authors/${blogger.user_id}`)}>
                        View public page
                      </button>
                    )}
                    <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={busy === `user-${blogger.user_id}`} onClick={() => void review(blogger, 'suspended')}>
                      Suspend
                    </button>
                  </>
                )}
              </div>
            </article>
          ))}
        </>
      )}

      {view === 'stories' && (
        <>
          {posts && posts.length === 0 && (
            <div className="explore-empty">
              <strong>No published stories yet.</strong>
            </div>
          )}
          {posts?.map((post) => (
            <article className="admin-card" key={post.id}>
              <div className="admin-card-top">
                <div>
                  <h3>{post.title}</h3>
                  <span className="admin-card-meta">
                    {post.kind === 'guide' ? 'YatraOne guide' : `by ${post.author?.full_name ?? 'unknown'} (${post.author_email ?? ''})`}
                    {post.destination_name ? ` · ${post.place_name ?? post.destination_name}` : ''}
                    {post.published_at ? ` · ${formatDay(post.published_at)}` : ''}
                    {` · ${post.photo_count} ${post.photo_count === 1 ? 'photo' : 'photos'}${post.has_video ? ' and a video' : ''}`}
                  </span>
                </div>
                <div className="admin-pills">
                  {post.is_sample && <span className="admin-pill">sample</span>}
                  {post.author_status && post.author_status !== 'approved' && (
                    <span className="admin-pill admin-pill--warn">author {post.author_status}</span>
                  )}
                  {post.is_hidden && <span className="admin-pill admin-pill--bad">hidden</span>}
                </div>
              </div>
              <p>{post.excerpt}</p>
              <div className="admin-actions">
                {!post.is_hidden && (!post.author_status || post.author_status === 'approved') && (
                  <button type="button" className="tourist-link-button" onClick={() => navigate(`/blogs/${post.slug}`)}>
                    Open story
                  </button>
                )}
                <button
                  type="button"
                  className={`tourist-link-button${post.is_hidden ? '' : ' tourist-link-button--danger'}`}
                  disabled={busy === `post-${post.id}`}
                  onClick={() => void toggle(post)}
                >
                  {post.is_hidden ? 'Show again' : 'Hide from public'}
                </button>
              </div>
            </article>
          ))}
        </>
      )}
    </div>
  )
}
