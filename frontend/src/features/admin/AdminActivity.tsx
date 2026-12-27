import { useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { listAuditLogs, type AuditEntry } from './api'

const ACTION_LABELS: Record<string, string> = {
  'user.created': 'Created an account',
  'user.status_changed': 'Changed account status',
  'user.role_changed': 'Changed account role',
  'provider.reviewed': 'Reviewed a guide profile',
  'provider.verification_reviewed': 'Reviewed a verification check',
  'vehicle.hidden': 'Hid a vehicle listing',
  'vehicle.shown': 'Allowed a vehicle listing again',
  'rental.status_changed': 'Changed a rental reservation',
  'comment.removed': 'Removed a story comment',
  'experience.approved': 'Approved an experience listing',
  'experience.sent_back': 'Sent an experience listing back',
  'experience.hidden': 'Hid an experience listing',
  'experience.shown': 'Allowed an experience listing again',
  'experience_booking.status_changed': 'Changed an experience booking',
}

const DETAIL_LABELS: Record<string, string> = {
  is_active: 'active',
  role: 'role',
  status: 'status',
  type: 'check',
  title: 'listing',
  story: 'story',
  reason: 'reason',
}

function describe(details: string | null) {
  if (!details) return ''
  try {
    const parsed = JSON.parse(details) as Record<string, unknown>
    return Object.entries(parsed)
      .filter(([key]) => key in DETAIL_LABELS)
      .map(([key, value]) => `${DETAIL_LABELS[key]}: ${typeof value === 'boolean' ? (value ? 'yes' : 'no') : String(value)}`)
      .join(' · ')
  } catch {
    return ''
  }
}

function stamp(iso: string) {
  const value = iso.endsWith('Z') || iso.includes('+') ? iso : `${iso}Z`
  return new Date(value).toLocaleString(undefined, { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })
}

export function AdminActivity() {
  const [entries, setEntries] = useState<AuditEntry[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    listAuditLogs()
      .then(setEntries)
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load the activity log.')))
  }, [])

  return (
    <div className="dashboard-panel">
      <p className="admin-card-meta">The latest 300 staff actions, newest first. Every change made from this console is recorded here.</p>
      {error && <p className="explore-error" role="alert">{error}</p>}
      {entries && entries.length === 0 && (
        <div className="explore-empty">
          <strong>No staff actions recorded yet.</strong>
        </div>
      )}
      {entries && entries.length > 0 && (
        <div className="admin-table-wrap">
          <table className="admin-table">
            <thead>
              <tr>
                <th>When</th>
                <th>Staff member</th>
                <th>Action</th>
                <th>Affected account</th>
                <th>Details</th>
              </tr>
            </thead>
            <tbody>
              {entries.map((entry) => (
                <tr key={entry.id}>
                  <td>{stamp(entry.created_at)}</td>
                  <td>{entry.actor_name ?? `#${entry.actor_user_id}`}</td>
                  <td>{ACTION_LABELS[entry.action] ?? entry.action}</td>
                  <td>{entry.target_name ?? (entry.target_user_id ? `#${entry.target_user_id}` : '—')}</td>
                  <td>{describe(entry.details)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
