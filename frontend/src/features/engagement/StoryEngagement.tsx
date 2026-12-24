import { useEffect, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { initials } from '../blogs/media'
import { getEngagement, postComment, removeComment, setLiked, type StoryComment, type StoryEngagement as Engagement } from './api'
import './engagement.css'

type Props = {
  slug: string
  storyAuthorId: number | null
  onRequireLogin: () => void
}

const MAX_LENGTH = 1000

function when(iso: string) {
  const minutes = Math.round((Date.now() - new Date(iso).getTime()) / 60000)
  if (minutes < 1) return 'just now'
  if (minutes < 60) return `${minutes} min ago`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `${hours} h ago`
  return new Date(iso).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' })
}

function plural(count: number, one: string, many: string) {
  return `${count} ${count === 1 ? one : many}`
}

type ComposerProps = {
  placeholder: string
  submitLabel: string
  autoFocus?: boolean
  onSubmit: (body: string) => Promise<boolean>
  onCancel?: () => void
}

function Composer({ placeholder, submitLabel, autoFocus, onSubmit, onCancel }: ComposerProps) {
  const [body, setBody] = useState('')
  const [saving, setSaving] = useState(false)
  const trimmed = body.trim()

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (!trimmed || saving) return
    setSaving(true)
    const ok = await onSubmit(body)
    setSaving(false)
    if (ok) setBody('')
  }

  return (
    <form className="story-composer" onSubmit={(event) => void submit(event)}>
      <textarea
        value={body}
        onChange={(event) => setBody(event.target.value)}
        placeholder={placeholder}
        aria-label={placeholder}
        maxLength={MAX_LENGTH}
        rows={3}
        autoFocus={autoFocus}
      />
      <div className="story-composer-row">
        <small className={trimmed.length > MAX_LENGTH - 100 ? 'story-composer-count is-near' : 'story-composer-count'}>
          {trimmed.length > MAX_LENGTH - 100 ? `${MAX_LENGTH - body.length} characters left` : ''}
        </small>
        {onCancel && (
          <button type="button" className="tourist-link-button" onClick={onCancel}>
            Cancel
          </button>
        )}
        <button type="submit" className="tourist-primary story-composer-submit" disabled={!trimmed || saving}>
          {saving ? 'Posting…' : submitLabel}
        </button>
      </div>
    </form>
  )
}

type CommentProps = {
  comment: StoryComment
  isReply?: boolean
  replyingTo: number | null
  onReply: (id: number | null) => void
  onSubmitReply: (parentId: number, body: string) => Promise<boolean>
  onRemove: (id: number) => void
}

function CommentItem({ comment, isReply, replyingTo, onReply, onSubmitReply, onRemove }: CommentProps) {
  const threadId = comment.id
  return (
    <li className={isReply ? 'story-comment story-comment--reply' : 'story-comment'}>
      <div className="story-comment-main">
        <span className={comment.removed ? 'story-comment-avatar is-removed' : 'story-comment-avatar'} aria-hidden="true">
          {comment.author ? initials(comment.author.name) : '–'}
        </span>
        <div className="story-comment-content">
          {comment.removed ? (
            <p className="story-comment-removed">This comment was removed.</p>
          ) : (
            <>
              <div className="story-comment-meta">
                <strong>{comment.author?.name}</strong>
                {comment.author?.label && <span className="story-comment-label">{comment.author.label}</span>}
                <time dateTime={comment.created_at}>{when(comment.created_at)}</time>
              </div>
              <p className="story-comment-body">{comment.body}</p>
              <div className="story-comment-actions">
                <button type="button" onClick={() => onReply(replyingTo === threadId ? null : threadId)}>
                  Reply
                </button>
                {comment.can_remove && (
                  <button type="button" onClick={() => onRemove(comment.id)}>
                    Remove
                  </button>
                )}
              </div>
            </>
          )}
        </div>
      </div>
      {replyingTo === threadId && (
        <div className="story-reply-box">
          <Composer
            placeholder={`Reply to ${comment.author?.name ?? 'this comment'}`}
            submitLabel="Reply"
            autoFocus
            onSubmit={async (body) => {
              const ok = await onSubmitReply(comment.id, body)
              if (ok) onReply(null)
              return ok
            }}
            onCancel={() => onReply(null)}
          />
        </div>
      )}
      {comment.replies.length > 0 && (
        <ul className="story-replies">
          {comment.replies.map((reply) => (
            <CommentItem
              key={reply.id}
              comment={reply}
              isReply
              replyingTo={replyingTo}
              onReply={onReply}
              onSubmitReply={onSubmitReply}
              onRemove={onRemove}
            />
          ))}
        </ul>
      )}
    </li>
  )
}

export function StoryEngagement({ slug, storyAuthorId, onRequireLogin }: Props) {
  const { user } = useAuth()
  const [data, setData] = useState<Engagement | null>(null)
  const [error, setError] = useState('')
  const [liking, setLiking] = useState(false)
  const [replyingTo, setReplyingTo] = useState<number | null>(null)
  const userId = user?.id ?? null
  const isOwnStory = userId !== null && userId === storyAuthorId

  useEffect(() => {
    let active = true
    getEngagement(slug)
      .then((next) => active && setData(next))
      .catch((loadError) => active && setError(getApiErrorMessage(loadError, 'Could not load likes and comments.')))
    return () => {
      active = false
    }
    // Reload when someone signs in or out so "liked by me" and remove buttons are right.
  }, [slug, userId])

  const toggleLike = async () => {
    if (!user) return onRequireLogin()
    if (!data || liking || isOwnStory) return
    setLiking(true)
    setError('')
    const wanted = !data.liked_by_me
    // Show the change straight away; the server's count replaces it.
    setData({ ...data, liked_by_me: wanted, like_count: data.like_count + (wanted ? 1 : -1) })
    try {
      setData(await setLiked(slug, wanted))
    } catch (likeError) {
      setData(data)
      setError(getApiErrorMessage(likeError, 'Could not save your like.'))
    } finally {
      setLiking(false)
    }
  }

  const submit = async (body: string, parentId: number | null = null) => {
    if (!user) {
      onRequireLogin()
      return false
    }
    setError('')
    try {
      setData(await postComment(slug, body, parentId))
      return true
    } catch (postError) {
      setError(getApiErrorMessage(postError, 'Could not post your comment.'))
      return false
    }
  }

  const remove = async (commentId: number) => {
    if (!window.confirm('Remove this comment?')) return
    setError('')
    try {
      await removeComment(commentId)
      setData(await getEngagement(slug))
    } catch (removeError) {
      setError(getApiErrorMessage(removeError, 'Could not remove the comment.'))
    }
  }

  return (
    <section className="story-engagement" aria-labelledby="story-comments-title">
      <div className="story-like-bar">
        <button
          type="button"
          className={data?.liked_by_me ? 'story-like is-liked' : 'story-like'}
          aria-pressed={data?.liked_by_me ?? false}
          onClick={() => void toggleLike()}
          disabled={!data || isOwnStory}
          title={isOwnStory ? 'Readers can like your story' : undefined}
        >
          <span aria-hidden="true">{data?.liked_by_me ? '♥' : '♡'}</span>
          {data?.liked_by_me ? 'Liked' : 'Like'}
        </button>
        {data && (
          <span className="story-like-count">
            {plural(data.like_count, 'like', 'likes')} · {plural(data.comment_count, 'comment', 'comments')}
          </span>
        )}
      </div>

      <h2 id="story-comments-title">Comments</h2>
      {error && (
        <p className="explore-error" role="alert">
          {error}
        </p>
      )}

      {user ? (
        <Composer placeholder="Share a thought or ask the author a question" submitLabel="Post comment" onSubmit={(body) => submit(body)} />
      ) : (
        <div className="story-signin">
          <p>Sign in to like this story or join the conversation.</p>
          <button type="button" className="tourist-secondary" onClick={onRequireLogin}>
            Sign in
          </button>
        </div>
      )}

      {data && data.comments.length === 0 && <p className="story-comments-empty">No comments yet.</p>}
      {data && data.comments.length > 0 && (
        <ul className="story-comments">
          {data.comments.map((item) => (
            <CommentItem
              key={item.id}
              comment={item}
              replyingTo={replyingTo}
              onReply={(id) => (user ? setReplyingTo(id) : onRequireLogin())}
              onSubmitReply={(parentId, body) => submit(body, parentId)}
              onRemove={(id) => void remove(id)}
            />
          ))}
        </ul>
      )}
    </section>
  )
}
