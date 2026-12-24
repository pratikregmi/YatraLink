import { useCallback, useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { formatDay } from '../explore/labels'
import { listAdminComments, removeAdminComment, type AdminComment } from './api'

type Filter = 'visible' | 'removed' | 'all'

const ROLE_LABELS: Record<string, string> = { TOURIST: 'Tourist', LOCAL_GUIDE: 'Guide', PROVIDER: 'Provider', ADMIN: 'Admin', BLOGGER: 'Storyteller' }

export function AdminComments({ navigate, onChanged }: { navigate: (path: string) => void; onChanged: () => void }) {
  const [filter, setFilter] = useState<Filter>('visible')
  const [comments, setComments] = useState<AdminComment[] | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<number | null>(null)

  const load = useCallback(() => {
    listAdminComments(filter === 'all' ? undefined : filter === 'removed')
      .then(setComments)
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load comments.')))
  }, [filter])

  useEffect(load, [load])

  const remove = async (item: AdminComment) => {
    if (!window.confirm(`Remove this comment by ${item.author_name}?`)) return
    setBusy(item.id)
    setError('')
    try {
      await removeAdminComment(item.id)
      load()
      onChanged()
    } catch (removeError) {
      setError(getApiErrorMessage(removeError, 'Could not remove this comment.'))
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="dashboard-panel">
      <div className="admin-subtabs" role="tablist" aria-label="Comment filter">
        {(
          [
            ['visible', 'Showing on stories'],
            ['removed', 'Removed'],
            ['all', 'All'],
          ] as Array<[Filter, string]>
        ).map(([value, label]) => (
          <button type="button" role="tab" key={value} aria-selected={filter === value} className={filter === value ? 'is-active' : ''} onClick={() => setFilter(value)}>
            {label}
          </button>
        ))}
      </div>

      {error && <p className="explore-error" role="alert">{error}</p>}
      {comments && comments.length === 0 && (
        <div className="explore-empty">
          <strong>{filter === 'removed' ? 'No removed comments.' : 'No comments yet.'}</strong>
          <p>Readers’ comments and replies on stories appear here, newest first.</p>
        </div>
      )}
      {comments?.map((item) => (
        <article className="admin-card" key={item.id}>
          <div className="admin-card-top">
            <div>
              <h3>
                {item.author_name} <span className="admin-card-meta">({ROLE_LABELS[item.author_role] ?? item.author_role} · {item.author_email})</span>
              </h3>
              <span className="admin-card-meta">
                {item.is_reply ? 'Reply' : 'Comment'} on{' '}
                <button type="button" className="tourist-link-button admin-inline-link" onClick={() => navigate(`/blogs/${item.story_slug}`)}>
                  {item.story_title}
                </button>{' '}
                · {formatDay(item.created_at)}
              </span>
            </div>
            {item.removed && <span className="admin-pill admin-pill--bad">removed</span>}
          </div>
          {item.removed ? (
            <p className="booking-note">Removed{item.removed_at ? ` on ${formatDay(item.removed_at)}` : ''}. The text is no longer stored.</p>
          ) : (
            <p className="admin-comment-body">{item.body}</p>
          )}
          {!item.removed && (
            <div className="admin-actions">
              <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={busy === item.id} onClick={() => void remove(item)}>
                Remove comment
              </button>
            </div>
          )}
        </article>
      ))}
    </div>
  )
}
