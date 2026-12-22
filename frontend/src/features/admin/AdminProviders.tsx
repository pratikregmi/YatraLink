import { useCallback, useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { CATEGORY_LABELS, formatDay, formatRate } from '../explore/labels'
import type { VerificationStatus } from '../guide/api'
import { listAdminProviders, reviewProvider, reviewVerification, type AdminProvider, type ProviderStatus } from './api'

const VERIFICATION_LABELS = { id: 'Government ID', certificate: 'Licence / certificate', experience: 'Work experience', phone: 'Phone' } as const
const STATUS_PILL: Record<ProviderStatus, string> = { pending: 'warn', approved: 'ok', rejected: 'bad', suspended: 'bad' }

export function AdminProviders({ onChanged }: { onChanged: () => void }) {
  const [filter, setFilter] = useState<ProviderStatus | ''>('pending')
  const [providers, setProviders] = useState<AdminProvider[] | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<string | null>(null)

  const load = useCallback(() => {
    listAdminProviders(filter || undefined)
      .then((data) => {
        setProviders(data)
        setError('')
      })
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load guides.')))
  }, [filter])

  useEffect(load, [load])

  const run = async (key: string, action: () => Promise<unknown>) => {
    setBusy(key)
    setError('')
    try {
      await action()
      load()
      onChanged()
    } catch (actionError) {
      setError(getApiErrorMessage(actionError, 'That action failed.'))
    } finally {
      setBusy(null)
    }
  }

  const setProviderStatus = (provider: AdminProvider, status: ProviderStatus) =>
    run(`p${provider.id}`, () => reviewProvider(provider.id, status))

  const setVerificationStatus = (provider: AdminProvider, verificationId: number, status: VerificationStatus) => {
    let reason: string | undefined
    if (status === 'rejected') {
      reason = window.prompt('Why is this check not approved? The guide will see this reason.')?.trim()
      if (!reason) return
    }
    void run(`v${verificationId}`, () => reviewVerification(provider.id, verificationId, status, reason))
  }

  return (
    <div className="dashboard-panel">
      <div className="admin-toolbar">
        <label className="language-filter">
          <span>Show</span>
          <select value={filter} onChange={(event) => setFilter(event.target.value as ProviderStatus | '')}>
            <option value="pending">Waiting for review</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
            <option value="suspended">Suspended</option>
            <option value="">All guides</option>
          </select>
        </label>
      </div>

      {error && <p className="explore-error" role="alert">{error}</p>}
      {providers && providers.length === 0 && (
        <div className="explore-empty">
          <strong>No guides in this list.</strong>
          <p>New guide sign-ups appear under “Waiting for review”.</p>
        </div>
      )}

      {providers?.map((provider) => (
        <article className="admin-card" key={provider.id}>
          <div className="admin-card-top">
            <div>
              <h3>{provider.full_name}</h3>
              <span className="admin-card-meta">
                {provider.email} {provider.email_verified ? '· email confirmed' : '· email NOT confirmed'} · joined{' '}
                {provider.created_at ? formatDay(provider.created_at) : '—'}
              </span>
            </div>
            <span className={`admin-pill admin-pill--${STATUS_PILL[provider.status]}`}>{provider.status}</span>
          </div>

          {!provider.profile_complete ? (
            <p className="booking-note">This guide signed up but hasn’t completed their profile yet, so it can’t be approved.</p>
          ) : (
            <>
              <span className="admin-card-meta">
                {CATEGORY_LABELS[provider.category]} · {provider.years_experience} yrs ·{' '}
                {formatRate(provider.daily_rate) ? `${formatRate(provider.daily_rate)}/day` : 'no rate'} · languages:{' '}
                {provider.languages.join(', ') || '—'} · covers: {provider.destinations.join(', ') || '—'}
              </span>
              <p>{provider.bio}</p>
            </>
          )}

          <div className="dashboard-panel">
            {provider.verifications.length === 0 && <span className="booking-note">No verification checks submitted.</span>}
            {provider.verifications.map((record) => (
              <div className="admin-verification" key={record.id}>
                <strong>{VERIFICATION_LABELS[record.verification_type]}</strong>
                <span>{record.value}</span>
                <span className={`verification-status verification-status--${record.status}`}>{record.status}</span>
                <div className="admin-actions">
                  {record.status !== 'approved' && (
                    <button type="button" className="tourist-link-button" disabled={busy === `v${record.id}`} onClick={() => setVerificationStatus(provider, record.id, 'approved')}>
                      Approve check
                    </button>
                  )}
                  {record.status !== 'rejected' && (
                    <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={busy === `v${record.id}`} onClick={() => setVerificationStatus(provider, record.id, 'rejected')}>
                      Reject
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>

          <div className="admin-actions">
            {provider.status !== 'approved' && (
              <button
                type="button"
                className="tourist-primary"
                disabled={!provider.profile_complete || busy === `p${provider.id}`}
                onClick={() => void setProviderStatus(provider, 'approved')}
              >
                Approve guide
              </button>
            )}
            {provider.status === 'pending' && (
              <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={busy === `p${provider.id}`} onClick={() => void setProviderStatus(provider, 'rejected')}>
                Reject
              </button>
            )}
            {provider.status === 'approved' && (
              <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={busy === `p${provider.id}`} onClick={() => void setProviderStatus(provider, 'suspended')}>
                Suspend
              </button>
            )}
          </div>
        </article>
      ))}
    </div>
  )
}
