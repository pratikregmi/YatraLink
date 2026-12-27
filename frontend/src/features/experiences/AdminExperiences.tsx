import { useCallback, useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { formatDay } from '../explore/labels'
import { formatRupees } from '../rentals/api'
import {
  CATEGORY_MARK,
  describeWeekdays,
  formatDuration,
  listAdminExperiences,
  reviewExperience,
  setExperienceHidden,
  type AdminExperience,
} from './api'
import './experiences.css'

const MAX_NOTE = 500

function ReviewCard({ item, onDone }: { item: AdminExperience; onDone: (message: string) => void }) {
  const [sendingBack, setSendingBack] = useState(false)
  const [note, setNote] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const decide = async (decision: 'approve' | 'reject') => {
    if (decision === 'reject' && !note.trim()) {
      setError('Tell the guide what to change.')
      return
    }
    setBusy(true)
    setError('')
    try {
      await reviewExperience(item.id, decision, decision === 'reject' ? note.trim() : null)
      onDone(decision === 'approve' ? `Approved “${item.title}”.` : `Sent “${item.title}” back to ${item.guide.name}.`)
    } catch (reviewError) {
      setError(getApiErrorMessage(reviewError, 'Could not save your decision.'))
      setBusy(false)
    }
  }

  return (
    <article className="admin-card">
      <div className="admin-card-top">
        <div>
          <h3>
            <span aria-hidden="true">{CATEGORY_MARK[item.category]}</span> {item.title}
          </h3>
          <span className="admin-card-meta">
            {item.guide.name} ({item.guide_email}) · {item.category_label} · {item.destination.name}
            {item.submitted_at ? ` · sent ${formatDay(item.submitted_at)}` : ''}
          </span>
        </div>
        <div className="admin-pills">
          {item.guide_status !== 'approved' && <span className="admin-pill admin-pill--warn">guide profile {item.guide_status}</span>}
          {item.reviewed_at && <span className="admin-pill">edited after a review</span>}
        </div>
      </div>
      <p>
        <strong>{item.summary}</strong>
      </p>
      <div className="xp-admin-body">{item.description}</div>
      <p className="admin-card-meta">
        {formatRupees(item.price_per_person)} per person · {formatDuration(item.duration_minutes)} · up to {item.max_group} ·{' '}
        {describeWeekdays(item.weekdays)}
        {item.start_time ? ` at ${item.start_time}` : ''} · meet at {item.meeting_point}
        {item.includes ? ` · includes ${item.includes}` : ''}
      </p>

      {sendingBack && (
        <label className="xp-admin-note">
          <span>What should the guide change?</span>
          <textarea
            rows={3}
            maxLength={MAX_NOTE}
            autoFocus
            value={note}
            placeholder="e.g. Please say what travelers should bring, and check the meeting point."
            onChange={(event) => {
              setNote(event.target.value)
              setError('')
            }}
          />
          <small>
            {note.length}/{MAX_NOTE}. The guide sees this note and gets it by email.
          </small>
        </label>
      )}
      {error && (
        <p className="explore-error" role="alert">
          {error}
        </p>
      )}
      <div className="admin-actions">
        {sendingBack ? (
          <>
            <button type="button" className="tourist-primary" disabled={busy} onClick={() => void decide('reject')}>
              {busy ? 'Sending…' : 'Send back with note'}
            </button>
            <button type="button" className="tourist-link-button" disabled={busy} onClick={() => setSendingBack(false)}>
              Cancel
            </button>
          </>
        ) : (
          <>
            <button type="button" className="tourist-primary" disabled={busy} onClick={() => void decide('approve')}>
              {busy ? 'Saving…' : 'Approve'}
            </button>
            <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={busy} onClick={() => setSendingBack(true)}>
              Send back for changes
            </button>
          </>
        )}
      </div>
    </article>
  )
}

const STATE_LABEL: Record<AdminExperience['status'], string> = { pending: 'waiting', approved: 'approved', rejected: 'sent back' }

export function AdminExperiences({ navigate, onChanged }: { navigate: (path: string) => void; onChanged: () => void }) {
  const [items, setItems] = useState<AdminExperience[] | null>(null)
  const [view, setView] = useState<'review' | 'all'>('review')
  const [notice, setNotice] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<number | null>(null)

  const load = useCallback(() => {
    listAdminExperiences()
      .then((data) => {
        setItems(data)
        setError('')
      })
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load experiences.')))
  }, [])

  useEffect(load, [load])

  const done = (message: string) => {
    setNotice(message)
    load()
    onChanged()
  }

  const toggle = async (item: AdminExperience) => {
    setBusy(item.id)
    setError('')
    try {
      await setExperienceHidden(item.id, !item.hidden_by_admin)
      load()
    } catch (toggleError) {
      setError(getApiErrorMessage(toggleError, 'Could not update this experience.'))
    } finally {
      setBusy(null)
    }
  }

  const waiting = (items ?? [])
    .filter((item) => item.status === 'pending')
    .sort((a, b) => (a.submitted_at ?? '').localeCompare(b.submitted_at ?? ''))

  return (
    <div className="dashboard-panel">
      <div className="admin-subtabs" role="tablist" aria-label="Experiences admin">
        <button type="button" role="tab" aria-selected={view === 'review'} className={view === 'review' ? 'is-active' : ''} onClick={() => setView('review')}>
          Waiting for review{waiting.length ? ` (${waiting.length})` : ''}
        </button>
        <button type="button" role="tab" aria-selected={view === 'all'} className={view === 'all' ? 'is-active' : ''} onClick={() => setView('all')}>
          All listings{items ? ` (${items.length})` : ''}
        </button>
      </div>

      {error && (
        <p className="explore-error" role="alert">
          {error}
        </p>
      )}

      {view === 'review' && (
        <>
          <p className="booking-note">Guides write their own listings. Nothing is shown to travelers until you approve it here, and edits come back here too.</p>
          {notice && (
            <p className="xp-admin-notice" role="status">
              {notice}
            </p>
          )}
          {items && waiting.length === 0 && (
            <div className="explore-empty">
              <strong>No experiences waiting.</strong>
              <p>New listings and edits from guides show up here.</p>
            </div>
          )}
          {waiting.map((item) => (
            <ReviewCard key={`${item.id}-${item.submitted_at}`} item={item} onDone={done} />
          ))}
        </>
      )}

      {view === 'all' && (
        <>
          {items && items.length === 0 && (
            <div className="explore-empty">
              <strong>No experiences listed yet.</strong>
            </div>
          )}
          {items?.map((item) => (
            <article className="admin-card" key={item.id}>
              <div className="admin-card-top">
                <div>
                  <h3>{item.title}</h3>
                  <span className="admin-card-meta">
                    {item.guide.name} ({item.guide_email}) · {item.destination.name} · {formatRupees(item.price_per_person)} per person
                  </span>
                </div>
                <div className="admin-pills">
                  <span className={`admin-pill${item.status === 'approved' ? ' admin-pill--ok' : item.status === 'pending' ? ' admin-pill--warn' : ' admin-pill--bad'}`}>
                    {STATE_LABEL[item.status]}
                  </span>
                  {item.is_public && <span className="admin-pill admin-pill--ok">public</span>}
                  {!item.is_active && <span className="admin-pill">paused by guide</span>}
                  {item.hidden_by_admin && <span className="admin-pill admin-pill--bad">hidden</span>}
                </div>
              </div>
              <div className="admin-actions">
                {item.is_public && (
                  <button type="button" className="tourist-link-button" onClick={() => navigate(`/experiences/${item.id}`)}>
                    Open listing
                  </button>
                )}
                <button
                  type="button"
                  className={`tourist-link-button${item.hidden_by_admin ? '' : ' tourist-link-button--danger'}`}
                  disabled={busy === item.id}
                  onClick={() => void toggle(item)}
                >
                  {item.hidden_by_admin ? 'Show again' : 'Hide from travelers'}
                </button>
              </div>
            </article>
          ))}
        </>
      )}
    </div>
  )
}
