import { useCallback, useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { formatDay } from '../explore/labels'
import { dismissMessageReport, listReportedMessages, removeReportedMessage, type AdminReportedMessage } from '../messages/api'

const ROLE_LABELS: Record<string, string> = { TOURIST: 'Traveler', LOCAL_GUIDE: 'Guide', PROVIDER: 'Provider', ADMIN: 'Admin', BLOGGER: 'Storyteller' }

/** Private messages are only visible here after one of the two people reports them. */
export function AdminMessages({ onChanged }: { onChanged: () => void }) {
  const [showRemoved, setShowRemoved] = useState(false)
  const [items, setItems] = useState<AdminReportedMessage[] | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<number | null>(null)

  const load = useCallback(() => {
    listReportedMessages(showRemoved)
      .then(setItems)
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load reported messages.')))
  }, [showRemoved])

  useEffect(load, [load])

  const act = async (item: AdminReportedMessage, action: 'remove' | 'dismiss') => {
    const question = action === 'remove' ? `Remove this message from ${item.sender_name}? Its text will be deleted.` : 'Dismiss this report and keep the message?'
    if (!window.confirm(question)) return
    setBusy(item.id)
    setError('')
    try {
      await (action === 'remove' ? removeReportedMessage(item.id) : dismissMessageReport(item.id))
      load()
      onChanged()
    } catch (actionError) {
      setError(getApiErrorMessage(actionError, 'Could not update this message.'))
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="dashboard-panel">
      <div className="admin-subtabs" role="tablist" aria-label="Reported message filter">
        {(
          [
            [false, 'Waiting for review'],
            [true, 'Including removed'],
          ] as Array<[boolean, string]>
        ).map(([value, label]) => (
          <button type="button" role="tab" key={label} aria-selected={showRemoved === value} className={showRemoved === value ? 'is-active' : ''} onClick={() => setShowRemoved(value)}>
            {label}
          </button>
        ))}
      </div>

      {error && <p className="explore-error" role="alert">{error}</p>}
      {items && items.length === 0 && (
        <div className="explore-empty">
          <strong>No reported messages.</strong>
          <p>Conversations between travelers and guides are private. A message shows here only when the person who received it reports it.</p>
        </div>
      )}
      {items?.map((item) => (
        <article className="admin-card" key={item.id}>
          <div className="admin-card-top">
            <div>
              <h3>
                {item.sender_name} <span className="admin-card-meta">({ROLE_LABELS[item.sender_role] ?? item.sender_role} · {item.sender_email})</span>
              </h3>
              <span className="admin-card-meta">
                Between {item.traveler_name} and {item.provider_name} · sent {formatDay(item.created_at)}
                {item.reported_by_name ? ` · reported by ${item.reported_by_name}` : ''}
                {item.reported_at ? ` on ${formatDay(item.reported_at)}` : ''}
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
              <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={busy === item.id} onClick={() => void act(item, 'remove')}>
                Remove message
              </button>
              <button type="button" className="tourist-link-button" disabled={busy === item.id} onClick={() => void act(item, 'dismiss')}>
                Dismiss report
              </button>
            </div>
          )}
        </article>
      ))}
    </div>
  )
}
