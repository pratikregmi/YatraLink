import { useEffect, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { formatSavedAt, getSavedSummaries, isNetworkError, saveSummariesOffline } from '../../lib/offline'
import '../../components/offline/offline.css'
import { createPlan, formatPlanDate, listPlans, type PlanSummary } from './api'
import './trips.css'

type PlansSectionProps = {
  navigate: (path: string) => void
  /** The signed-in traveler. Without one (session lost offline), only saved copies are shown. */
  userId?: number
}

/** The traveler's trip plans, at the top of My trips. */
export function PlansSection({ navigate, userId }: PlansSectionProps) {
  // Signed out offline: start from the copy saved on this device.
  const [initial] = useState(() => (userId === undefined ? getSavedSummaries<PlanSummary[]>() : null))
  const [plans, setPlans] = useState<PlanSummary[] | null>(() => (userId === undefined ? initial?.data ?? [] : null))
  const [error, setError] = useState('')
  const [creating, setCreating] = useState(false)
  const [title, setTitle] = useState('')
  const [startDate, setStartDate] = useState('')
  const [days, setDays] = useState(5)
  const [saving, setSaving] = useState(false)
  const [offlineCopy, setOfflineCopy] = useState<string | null>(() => initial?.savedAt ?? null)

  useEffect(() => {
    if (userId === undefined) return
    const applySaved = () => {
      const saved = getSavedSummaries<PlanSummary[]>(userId)
      if (!saved) return false
      setPlans(saved.data)
      setOfflineCopy(saved.savedAt)
      return true
    }
    listPlans()
      .then((data) => {
        setPlans(data)
        setOfflineCopy(null)
        saveSummariesOffline(userId, data)
      })
      .catch((loadError) => {
        if (!(isNetworkError(loadError) && applySaved())) setError(getApiErrorMessage(loadError, 'Could not load your trip plans.'))
      })
  }, [userId])

  const open = (id: number) => navigate(`/trips/plans/${id}`)

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (!title.trim()) return
    setSaving(true)
    setError('')
    try {
      const plan = await createPlan({ title: title.trim(), start_date: startDate || null, day_count: days })
      open(plan.id)
    } catch (createError) {
      setError(getApiErrorMessage(createError, 'Could not create the plan.'))
      setSaving(false)
    }
  }

  return (
    <section className="plans-section" aria-labelledby="plans-title">
      <div className="plans-section-heading">
        <div>
          <h2 id="plans-title" className="destination-section-title">Trip plans</h2>
          <p>Save places, stays, guides and rentals, then put them into days.</p>
        </div>
        {!creating && !offlineCopy && userId !== undefined && (
          <button type="button" className="tourist-primary" onClick={() => setCreating(true)}>
            ＋ New trip plan
          </button>
        )}
      </div>

      {creating && (
        <form className="plan-create" onSubmit={(event) => void submit(event)}>
          <label className="plan-create-title">
            <span>Trip name</span>
            <input
              autoFocus
              required
              maxLength={120}
              value={title}
              placeholder="e.g. Two weeks in Nepal"
              onChange={(event) => setTitle(event.target.value)}
            />
          </label>
          <label>
            <span>Start date (optional)</span>
            <input type="date" value={startDate} onChange={(event) => setStartDate(event.target.value)} />
          </label>
          <label>
            <span>Days</span>
            <select value={days} onChange={(event) => setDays(Number(event.target.value))}>
              {Array.from({ length: 30 }, (_, index) => index + 1).map((value) => (
                <option key={value} value={value}>{value}</option>
              ))}
            </select>
          </label>
          <div className="plan-create-actions">
            <button type="submit" className="tourist-primary" disabled={saving || !title.trim()}>
              {saving ? 'Creating…' : 'Create plan'}
            </button>
            <button type="button" className="tourist-link-button" onClick={() => setCreating(false)}>Cancel</button>
          </div>
        </form>
      )}

      {offlineCopy && (
        <p className="offline-copy-note" role="status">
          <span aria-hidden="true">📴</span>
          <strong>Saved on this device {formatSavedAt(offlineCopy)}.</strong> Open a plan you’ve opened before to read it offline.
        </p>
      )}

      {error && <p className="explore-error" role="alert">{error}</p>}

      {plans && plans.length === 0 && !creating && (
        <div className="plans-empty">
          <span aria-hidden="true">🗺️</span>
          <div>
            <strong>No trip plans yet</strong>
            <p>Start one here, or tap “Add to trip” on any destination, stay, guide, rental or culture page.</p>
          </div>
        </div>
      )}

      {plans && plans.length > 0 && (
        <div className="plan-cards">
          {plans.map((plan) => (
            <article className="plan-card" key={plan.id}>
              <h3>
                <button type="button" onClick={() => open(plan.id)}>{plan.title}</button>
              </h3>
              <span className="plan-card-meta">
                {plan.start_date ? `From ${formatPlanDate(plan.start_date)} · ` : ''}
                {plan.day_count} day{plan.day_count === 1 ? '' : 's'} · {plan.item_count} saved
              </span>
              {plan.places.length > 0 && (
                <span className="plan-card-places">📍 {plan.places.slice(0, 4).join(' → ')}{plan.places.length > 4 ? ' …' : ''}</span>
              )}
            </article>
          ))}
        </div>
      )}
    </section>
  )
}
