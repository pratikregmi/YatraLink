import { useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { listMyVerifications, submitVerification, type Verification, type VerificationType } from './api'

const TYPES: Array<{ type: VerificationType; title: string; hint: string; placeholder: string }> = [
  { type: 'certificate', title: 'Guide licence or certificate', hint: 'Licence number and the body that issued it.', placeholder: 'e.g. Trekking guide licence no. … issued by …' },
  { type: 'id', title: 'Government ID', hint: 'The ID type and the last 4 characters only. The team will contact you to check it.', placeholder: 'e.g. Citizenship certificate, ends 4821' },
  { type: 'experience', title: 'Work experience', hint: 'An agency, hotel or reference you have guided for.', placeholder: 'e.g. Guided for … Treks since 2019' },
  { type: 'phone', title: 'Phone number', hint: 'A number the team can call to confirm it is yours.', placeholder: 'e.g. +977 98…' },
]

const STATUS_TEXT = { pending: 'Waiting for review', approved: '✓ Approved', rejected: 'Not approved' } as const

export function GuideVerifications({ onChanged }: { onChanged: () => void }) {
  const [records, setRecords] = useState<Verification[]>([])
  const [drafts, setDrafts] = useState<Partial<Record<VerificationType, string>>>({})
  const [busy, setBusy] = useState<VerificationType | null>(null)
  const [error, setError] = useState('')

  const load = () => {
    listMyVerifications().then(setRecords).catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load checks.')))
  }

  useEffect(load, [])

  const submit = async (type: VerificationType) => {
    const value = drafts[type]?.trim()
    if (!value) return setError('Add the details before submitting.')
    setBusy(type)
    setError('')
    try {
      await submitVerification(type, value)
      setDrafts((current) => ({ ...current, [type]: '' }))
      load()
      onChanged()
    } catch (submitError) {
      setError(getApiErrorMessage(submitError, 'Could not submit this check.'))
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="dashboard-panel">
      <p className="booking-note">
        Travelers see how many checks the YatraLink team has approved, never the details you send. Each approved check raises your trust level.
      </p>
      {error && <p className="explore-error" role="alert">{error}</p>}
      <div className="verification-grid">
        {TYPES.map((item) => {
          const record = records.find((entry) => entry.verification_type === item.type)
          const canSubmit = !record || record.status !== 'approved'
          return (
            <article className="verification-card" key={item.type}>
              <div className="verification-card-top">
                <h3>{item.title}</h3>
                {record && <span className={`verification-status verification-status--${record.status}`}>{STATUS_TEXT[record.status]}</span>}
              </div>
              <p className="booking-note">{item.hint}</p>
              {record && <p className="verification-value">Submitted: {record.value}</p>}
              {record?.status === 'rejected' && record.review_reason && (
                <p className="explore-error">Reason: {record.review_reason}</p>
              )}
              {canSubmit && (
                <div className="verification-input">
                  <input
                    value={drafts[item.type] ?? ''}
                    maxLength={500}
                    placeholder={item.placeholder}
                    onChange={(event) => setDrafts((current) => ({ ...current, [item.type]: event.target.value }))}
                  />
                  <button type="button" className="tourist-primary" disabled={busy === item.type} onClick={() => void submit(item.type)}>
                    {record ? 'Resubmit' : 'Submit'}
                  </button>
                </div>
              )}
            </article>
          )
        })}
      </div>
    </div>
  )
}
