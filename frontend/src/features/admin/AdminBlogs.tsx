import { useCallback, useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { formatDay } from '../explore/labels'
import {
  listAdminBloggers,
  listAdminBlogPosts,
  reviewBlogger,
  setBlogPostHidden,
  type AdminBlogger,
  type AdminBlogPost,
  type BloggerStatus,
} from './api'

const STATUS_PILL: Record<BloggerStatus, string> = {
  pending: 'admin-pill admin-pill--warn',
  approved: 'admin-pill admin-pill--ok',
  rejected: 'admin-pill admin-pill--bad',
  suspended: 'admin-pill admin-pill--bad',
}

const ORDER: Record<BloggerStatus, number> = { pending: 0, approved: 1, suspended: 2, rejected: 3 }

type View = 'storytellers' | 'stories'

export function AdminBlogs({ navigate, onChanged }: { navigate: (path: string) => void; onChanged: () => void }) {
  const [view, setView] = useState<View>('storytellers')
  const [bloggers, setBloggers] = useState<AdminBlogger[] | null>(null)
  const [posts, setPosts] = useState<AdminBlogPost[] | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<string | null>(null)

  const load = useCallback(() => {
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

  return (
    <div className="dashboard-panel">
      <div className="admin-subtabs" role="tablist" aria-label="Stories admin">
        <button type="button" role="tab" aria-selected={view === 'storytellers'} className={view === 'storytellers' ? 'is-active' : ''} onClick={() => setView('storytellers')}>
          Storytellers{pending ? ` (${pending} waiting)` : ''}
        </button>
        <button type="button" role="tab" aria-selected={view === 'stories'} className={view === 'stories' ? 'is-active' : ''} onClick={() => setView('stories')}>
          Published stories{posts ? ` (${posts.length})` : ''}
        </button>
      </div>

      {error && <p className="explore-error" role="alert">{error}</p>}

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
                    {post.kind === 'guide' ? 'YatraLink guide' : `by ${post.author?.full_name ?? 'unknown'} (${post.author_email ?? ''})`}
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
