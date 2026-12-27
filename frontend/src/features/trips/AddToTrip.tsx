import { useEffect, useRef, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { goTo, requireTravelerLoginHere } from '../../lib/navigation'
import { addPlanItem, createPlan, listPlans, type ItemKind, type PlanSummary } from './api'
import './trips.css'

type AddToTripProps = {
  kind: Exclude<ItemKind, 'note'>
  refId: string | number
  /** What is being added, for the button's accessible name and the confirmation. */
  name: string
  variant?: 'default' | 'light' | 'small'
}

/** "Add to trip": saves a place or listing to the ideas list of one of the traveler's plans. */
export function AddToTrip({ kind, refId, name, variant = 'default' }: AddToTripProps) {
  const { user } = useAuth()
  const [open, setOpen] = useState(false)
  const [plans, setPlans] = useState<PlanSummary[] | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [added, setAdded] = useState<{ id: number; title: string } | null>(null)
  const [newTitle, setNewTitle] = useState('')
  const rootRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    const onPointer = (event: PointerEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) setOpen(false)
    }
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('pointerdown', onPointer)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('pointerdown', onPointer)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const toggle = () => {
    if (!user) {
      requireTravelerLoginHere()
      return
    }
    if (open) {
      setOpen(false)
      return
    }
    setOpen(true)
    setAdded(null)
    setError('')
    listPlans()
      .then(setPlans)
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load your trip plans.')))
  }

  const addTo = async (planId: number, title: string) => {
    setBusy(true)
    setError('')
    try {
      await addPlanItem(planId, { kind, ref: String(refId) })
      setAdded({ id: planId, title })
    } catch (addError) {
      setError(getApiErrorMessage(addError, 'Could not add this to your plan.'))
    } finally {
      setBusy(false)
    }
  }

  const createAndAdd = async (event: FormEvent) => {
    event.preventDefault()
    const title = newTitle.trim()
    if (!title) return
    setBusy(true)
    setError('')
    let created: { id: number; title: string } | null = null
    try {
      const plan = await createPlan({ title, day_count: 3 })
      created = { id: plan.id, title: plan.title }
      await addPlanItem(plan.id, { kind, ref: String(refId) })
      setNewTitle('')
      setAdded(created)
    } catch (createError) {
      if (created) {
        // The plan exists now: list it, so trying again adds to it instead of making a second one.
        const madeTitle = created.title
        setNewTitle('')
        listPlans().then(setPlans).catch(() => undefined)
        setError(`Made “${madeTitle}”, but couldn’t add ${name} to it. ${getApiErrorMessage(createError, '')} Pick the plan above to try again.`.replace(/\s+/g, ' '))
      } else {
        setError(getApiErrorMessage(createError, 'Could not create the plan.'))
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className={`add-to-trip add-to-trip--${variant}`} ref={rootRef}>
      <button
        type="button"
        className="add-to-trip-button"
        aria-expanded={open}
        aria-label={`Add ${name} to a trip plan`}
        onClick={toggle}
      >
        <span aria-hidden="true">＋</span> Add to trip
      </button>

      {open && (
        <div className="add-to-trip-panel" role="dialog" aria-label={`Add ${name} to a trip plan`}>
          {added ? (
            <div className="add-to-trip-done" role="status">
              <strong>✓ Added to {added.title}</strong>
              <span>It’s in your ideas. Pick a day for it in the planner.</span>
              <button type="button" className="tourist-primary" onClick={() => goTo(`/trips/plans/${added.id}`)}>
                Open plan →
              </button>
            </div>
          ) : (
            <>
              <span className="add-to-trip-heading">Add {name} to…</span>
              {!plans && !error && <span className="add-to-trip-loading">Loading your plans…</span>}
              {plans && plans.length > 0 && (
                <ul className="add-to-trip-list">
                  {plans.map((plan) => (
                    <li key={plan.id}>
                      <button type="button" disabled={busy} onClick={() => void addTo(plan.id, plan.title)}>
                        <strong>{plan.title}</strong>
                        <small>
                          {plan.day_count} day{plan.day_count === 1 ? '' : 's'} · {plan.item_count} saved
                        </small>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
              <form className="add-to-trip-new" onSubmit={(event) => void createAndAdd(event)}>
                <label>
                  <span>{plans && plans.length > 0 ? 'Or start a new plan' : 'Start your first trip plan'}</span>
                  <input
                    value={newTitle}
                    maxLength={120}
                    placeholder="e.g. Spring in Pokhara"
                    onChange={(event) => setNewTitle(event.target.value)}
                  />
                </label>
                <button type="submit" className="tourist-primary" disabled={busy || !newTitle.trim()}>
                  Create
                </button>
              </form>
            </>
          )}
          {error && <p className="explore-error" role="alert">{error}</p>}
        </div>
      )}
    </div>
  )
}
