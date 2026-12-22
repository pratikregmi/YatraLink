import { useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { formatDay } from '../explore/labels'
import { listAdminUsers, setUserActive, type AdminUser } from './api'

const ROLE_LABELS: Record<string, string> = { TOURIST: 'Tourist', LOCAL_GUIDE: 'Local guide', PROVIDER: 'Provider', ADMIN: 'Admin', BLOGGER: 'Storyteller' }

export function AdminUsers() {
  const { user: me } = useAuth()
  const [users, setUsers] = useState<AdminUser[]>([])
  const [query, setQuery] = useState('')
  const [error, setError] = useState('')

  const load = () => {
    listAdminUsers().then(setUsers).catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load users.')))
  }

  useEffect(load, [])

  const toggle = async (user: AdminUser) => {
    const verb = user.is_active ? 'Deactivate' : 'Reactivate'
    if (!window.confirm(`${verb} ${user.email}?`)) return
    try {
      await setUserActive(user.id, !user.is_active)
      load()
    } catch (toggleError) {
      setError(getApiErrorMessage(toggleError, 'Could not update this account.'))
    }
  }

  const needle = query.trim().toLowerCase()
  const shown = needle
    ? users.filter((user) => user.email.toLowerCase().includes(needle) || user.full_name.toLowerCase().includes(needle))
    : users

  return (
    <div className="dashboard-panel">
      <div className="admin-toolbar">
        <input type="search" placeholder="Search name or email" value={query} onChange={(event) => setQuery(event.target.value)} />
        <span className="booking-note">{shown.length} of {users.length} accounts</span>
      </div>
      {error && <p className="explore-error" role="alert">{error}</p>}
      <div className="admin-table-wrap">
        <table className="admin-table">
          <thead>
            <tr>
              <th>Name</th>
              <th>Email</th>
              <th>Type</th>
              <th>Email confirmed</th>
              <th>Status</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {shown.map((user) => (
              <tr key={user.id}>
                <td>{user.full_name}</td>
                <td>{user.email}</td>
                <td>{ROLE_LABELS[user.role] ?? user.role}</td>
                <td>
                  {user.email_verified_at ? (
                    <span className="admin-pill admin-pill--ok">{formatDay(user.email_verified_at)}</span>
                  ) : (
                    <span className="admin-pill admin-pill--warn">not yet</span>
                  )}
                </td>
                <td>
                  <span className={`admin-pill admin-pill--${user.is_active ? 'ok' : 'bad'}`}>{user.is_active ? 'active' : 'inactive'}</span>
                </td>
                <td>
                  {user.id !== me?.id && (
                    <button type="button" className={`tourist-link-button${user.is_active ? ' tourist-link-button--danger' : ''}`} onClick={() => void toggle(user)}>
                      {user.is_active ? 'Deactivate' : 'Reactivate'}
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
