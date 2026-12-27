import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { listDestinations, type DestinationSummary } from '../explore/api'
import { formatDay, initials } from '../explore/labels'
import { formatRupees } from '../rentals/api'
import {
  addExperience,
  BOOKING_STATUS_LABEL,
  CATEGORY_LABEL,
  CATEGORY_MARK,
  describeWeekdays,
  formatDuration,
  listExperienceBookings,
  listMyExperiences,
  setExperienceActive,
  setExperienceBookingStatus,
  updateExperience,
  WEEKDAYS,
  type ExperienceBooking,
  type ExperienceBookingStatus,
  type ExperienceCategory,
  type ExperienceInput,
  type MyExperience,
} from './api'
import '../rentals/rentals.css'
import './experiences.css'

const EMPTY: ExperienceInput = {
  category: 'cooking',
  title: '',
  summary: '',
  description: '',
  destination_slug: '',
  meeting_point: '',
  duration_minutes: 120,
  price_per_person: '',
  max_group: 6,
  weekdays: [],
  start_time: '',
  includes: '',
}

const CONFIRM: Partial<Record<ExperienceBookingStatus, string>> = {
  declined: 'Decline this request? The traveler will be told by email.',
  cancelled: 'Cancel this confirmed booking? The traveler will be told by email.',
}

function toInput(item: MyExperience): ExperienceInput {
  return {
    category: item.category,
    title: item.title,
    summary: item.summary,
    description: item.description,
    destination_slug: item.destination.slug,
    meeting_point: item.meeting_point,
    duration_minutes: item.duration_minutes,
    price_per_person: item.price_per_person,
    max_group: item.max_group,
    weekdays: item.weekdays,
    start_time: item.start_time ?? '',
    includes: item.includes ?? '',
  }
}

/** Where a listing stands, in the guide's words. */
function listingState(item: MyExperience, profileApproved: boolean): { label: string; tone: string; hint?: string } {
  if (item.hidden_by_admin) return { label: 'Hidden by YatraOne', tone: 'bad', hint: 'Contact support to find out why.' }
  if (item.status === 'pending') return { label: 'Waiting for review', tone: 'warn', hint: 'Our team checks every listing before travelers see it.' }
  if (item.status === 'rejected') return { label: 'Changes needed', tone: 'bad' }
  if (!item.is_active) return { label: 'Paused', tone: '', hint: 'Travelers can’t see it until you resume it.' }
  if (!profileApproved) return { label: 'Approved', tone: 'ok', hint: 'It goes live once your guide profile is approved.' }
  return { label: 'Live', tone: 'ok' }
}

function ExperienceForm({
  initial,
  editing,
  destinations,
  onSave,
  onCancel,
}: {
  initial: ExperienceInput
  editing: boolean
  destinations: DestinationSummary[]
  onSave: (input: ExperienceInput) => Promise<void>
  onCancel: () => void
}) {
  const [form, setForm] = useState(initial)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const set = <K extends keyof ExperienceInput>(key: K, value: ExperienceInput[K]) => setForm((current) => ({ ...current, [key]: value }))

  const toggleDay = (day: number) =>
    set('weekdays', form.weekdays.includes(day) ? form.weekdays.filter((item) => item !== day) : [...form.weekdays, day].sort())

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (form.weekdays.length === 0) {
      setError('Choose at least one day of the week it runs.')
      return
    }
    setSaving(true)
    setError('')
    try {
      await onSave({ ...form, start_time: form.start_time?.trim() || null, includes: form.includes?.trim() || null })
    } catch (saveError) {
      setError(getApiErrorMessage(saveError, 'Could not save this experience.'))
      setSaving(false)
    }
  }

  return (
    <form className="vehicle-form xp-form" onSubmit={(event) => void submit(event)}>
      <label>
        Kind of experience
        <select value={form.category} onChange={(event) => set('category', event.target.value as ExperienceCategory)}>
          {(Object.keys(CATEGORY_LABEL) as ExperienceCategory[]).map((category) => (
            <option key={category} value={category}>
              {CATEGORY_MARK[category]} {CATEGORY_LABEL[category]}
            </option>
          ))}
        </select>
      </label>
      <label>
        Destination
        <select required value={form.destination_slug} onChange={(event) => set('destination_slug', event.target.value)}>
          <option value="" disabled>
            Choose…
          </option>
          {destinations.map((item) => (
            <option key={item.slug} value={item.slug}>
              {item.name}
            </option>
          ))}
        </select>
      </label>
      <label className="vehicle-form-wide">
        Title
        <input required minLength={5} maxLength={120} value={form.title} onChange={(event) => set('title', event.target.value)} placeholder="Momo making in a family kitchen" />
      </label>
      <label className="vehicle-form-wide">
        One-line summary
        <input
          required
          minLength={20}
          maxLength={300}
          value={form.summary}
          onChange={(event) => set('summary', event.target.value)}
          placeholder="Fold and steam momos with a Newar family, then eat them together."
        />
      </label>
      <label className="vehicle-form-wide">
        What travelers will do
        <textarea
          required
          minLength={80}
          maxLength={5000}
          rows={5}
          value={form.description}
          onChange={(event) => set('description', event.target.value)}
          placeholder="Walk them through it, step by step. Leave a blank line between paragraphs."
        />
        <small className="xp-form-count">{form.description.trim().length} / 80 characters minimum</small>
      </label>
      <label>
        Price per person (Rs)
        <input
          required
          type="number"
          min="1"
          max="99999999"
          step="1"
          inputMode="numeric"
          value={form.price_per_person}
          onChange={(event) => set('price_per_person', event.target.value)}
          placeholder="2500"
        />
      </label>
      <label>
        Largest group
        <input required type="number" min={1} max={30} value={form.max_group} onChange={(event) => set('max_group', Number(event.target.value))} />
      </label>
      <label>
        How long (minutes)
        <input
          required
          type="number"
          min={30}
          max={720}
          step={15}
          value={form.duration_minutes}
          onChange={(event) => set('duration_minutes', Number(event.target.value))}
        />
        <small className="xp-form-count">{formatDuration(form.duration_minutes || 0)}</small>
      </label>
      <label>
        Starts at (optional)
        <input type="time" value={form.start_time ?? ''} onChange={(event) => set('start_time', event.target.value)} />
      </label>
      <fieldset className="vehicle-form-wide xp-form-days">
        <legend>Days it runs</legend>
        <div>
          {WEEKDAYS.map((label, day) => (
            <button
              type="button"
              key={label}
              className={form.weekdays.includes(day) ? 'is-on' : ''}
              aria-pressed={form.weekdays.includes(day)}
              onClick={() => toggleDay(day)}
            >
              {label}
            </button>
          ))}
        </div>
      </fieldset>
      <label className="vehicle-form-wide">
        Where you meet
        <input
          required
          minLength={2}
          maxLength={160}
          value={form.meeting_point}
          onChange={(event) => set('meeting_point', event.target.value)}
          placeholder="Asan Tole, by the Annapurna temple"
        />
      </label>
      <label className="vehicle-form-wide">
        What’s included (optional)
        <input maxLength={1000} value={form.includes ?? ''} onChange={(event) => set('includes', event.target.value)} placeholder="Ingredients, apron, lunch" />
      </label>
      <p className="booking-note vehicle-form-wide">
        {editing
          ? 'Saving sends your changes for review. The listing is hidden from travelers until it’s approved again; bookings you already have stay as they are.'
          : 'Our team reviews every new listing before travelers can see it. You’ll get an email when it’s approved.'}
      </p>
      {error && (
        <p className="explore-error vehicle-form-wide" role="alert">
          {error}
        </p>
      )}
      <div className="vehicle-form-actions">
        <button type="submit" className="tourist-primary" disabled={saving}>
          {saving ? 'Sending…' : 'Send for review'}
        </button>
        <button type="button" className="tourist-link-button" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  )
}

export function GuideExperiences({ approved }: { approved: boolean }) {
  const [items, setItems] = useState<MyExperience[] | null>(null)
  const [bookings, setBookings] = useState<ExperienceBooking[]>([])
  const [destinations, setDestinations] = useState<DestinationSummary[]>([])
  const [editing, setEditing] = useState<MyExperience | 'new' | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<string | null>(null)
  const [today] = useState(() => new Date().toISOString().slice(0, 10))

  const load = useCallback(() => {
    Promise.all([listMyExperiences(), listExperienceBookings()])
      .then(([mine, bookingData]) => {
        setItems(mine)
        setBookings(bookingData)
        setError('')
      })
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load your experiences.')))
  }, [])

  useEffect(() => {
    load()
    listDestinations()
      .then(setDestinations)
      .catch(() => setDestinations([]))
  }, [load])

  const save = async (input: ExperienceInput) => {
    if (editing === 'new') await addExperience(input)
    else if (editing) await updateExperience(editing.id, input)
    setEditing(null)
    load()
  }

  const toggleActive = async (item: MyExperience) => {
    setBusy(`xp-${item.id}`)
    setError('')
    try {
      await setExperienceActive(item.id, !item.is_active)
      load()
    } catch (toggleError) {
      setError(getApiErrorMessage(toggleError, 'Could not update this experience.'))
    } finally {
      setBusy(null)
    }
  }

  const act = async (booking: ExperienceBooking, status: ExperienceBookingStatus) => {
    const text = CONFIRM[status]
    if (text && !window.confirm(text)) return
    setBusy(`b-${booking.id}`)
    setError('')
    try {
      await setExperienceBookingStatus(booking.id, status)
      load()
    } catch (actionError) {
      setError(getApiErrorMessage(actionError, 'Could not update this booking.'))
    } finally {
      setBusy(null)
    }
  }

  const pending = bookings.filter((item) => item.status === 'requested')
  const confirmed = bookings.filter((item) => item.status === 'accepted')
  const history = bookings.filter((item) => !pending.includes(item) && !confirmed.includes(item))

  const bookingRow = (item: ExperienceBooking) => {
    const over = item.day < today
    const working = busy === `b-${item.id}`
    return (
      <article className="trip-card" key={item.id}>
        <span className="guide-card-avatar" aria-hidden="true">{initials(item.tourist_name)}</span>
        <div className="trip-card-body">
          <div className="trip-card-top">
            <strong className="trip-guide-link">{item.tourist_name}</strong>
            <span className={`trip-status trip-status--${item.status}`}>
              {item.status === 'requested' ? 'Needs your answer' : BOOKING_STATUS_LABEL[item.status]}
            </span>
          </div>
          <span className="trip-card-meta">
            {item.experience.title} · {formatDay(item.day)}
            {item.experience.start_time ? ` at ${item.experience.start_time}` : ''} · {item.people}{' '}
            {item.people === 1 ? 'person' : 'people'} · {formatRupees(item.price_snapshot)}
          </span>
          {item.notes && <p className="trip-notes">“{item.notes}”</p>}
          <div className="trip-actions">
            {item.status === 'requested' && (
              <>
                <button type="button" className="tourist-primary" disabled={working} onClick={() => void act(item, 'accepted')}>
                  Accept
                </button>
                <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={working} onClick={() => void act(item, 'declined')}>
                  Decline
                </button>
              </>
            )}
            {item.status === 'accepted' && (
              <>
                <button
                  type="button"
                  className="tourist-primary"
                  disabled={working || !over}
                  title={over ? undefined : 'Available after the day'}
                  onClick={() => void act(item, 'completed')}
                >
                  Mark as done
                </button>
                {!over && <span className="booking-note">You can mark it done after the day.</span>}
                <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={working} onClick={() => void act(item, 'cancelled')}>
                  Cancel booking
                </button>
              </>
            )}
          </div>
        </div>
      </article>
    )
  }

  return (
    <div className="dashboard-panel">
      {error && (
        <p className="explore-error" role="alert">
          {error}
        </p>
      )}

      {pending.length > 0 && (
        <>
          <h2 className="destination-section-title">Experience requests ({pending.length})</h2>
          <div className="trip-list">{pending.map(bookingRow)}</div>
        </>
      )}
      {confirmed.length > 0 && (
        <>
          <h2 className="destination-section-title">Confirmed</h2>
          <div className="trip-list">{confirmed.map(bookingRow)}</div>
        </>
      )}

      <div className="destination-stays-heading">
        <h2 className="destination-section-title">My experiences</h2>
        {editing === null && (
          <button type="button" className="tourist-primary" onClick={() => setEditing('new')}>
            + Add an experience
          </button>
        )}
      </div>

      {editing !== null && (
        <ExperienceForm
          key={editing === 'new' ? 'new' : editing.id}
          initial={editing === 'new' ? EMPTY : toInput(editing)}
          editing={editing !== 'new'}
          destinations={destinations}
          onSave={save}
          onCancel={() => setEditing(null)}
        />
      )}

      {items !== null && items.length === 0 && editing === null && (
        <div className="explore-empty">
          <strong>No experiences yet.</strong>
          <p>Teach a recipe, a craft or a walk you know well. Set your own price, group size and days. Travelers send requests and you accept or decline.</p>
        </div>
      )}

      {items && items.length > 0 && (
        <div className="dashboard-list">
          {items.map((item) => {
            const state = listingState(item, approved)
            return (
              <div key={item.id} className={item.is_public ? 'my-vehicle' : 'my-vehicle my-vehicle--off'}>
                <div className="my-vehicle-main">
                  <span className="vehicle-card-icon" aria-hidden="true">{CATEGORY_MARK[item.category]}</span>
                  <div>
                    <strong>{item.title}</strong>
                    <small>
                      {formatRupees(item.price_per_person)} per person · {formatDuration(item.duration_minutes)} · {describeWeekdays(item.weekdays)} ·{' '}
                      {item.destination.name}
                    </small>
                    <span className="xp-state">
                      <span className={`admin-pill${state.tone ? ` admin-pill--${state.tone}` : ''}`}>{state.label}</span>
                      {state.hint && <small>{state.hint}</small>}
                    </span>
                    {item.status === 'rejected' && item.review_note && (
                      <div className="xp-note" role="note">
                        <span>Note from the reviewer</span>
                        <p>{item.review_note}</p>
                      </div>
                    )}
                  </div>
                </div>
                <div className="my-vehicle-actions">
                  <button type="button" className="tourist-link-button" onClick={() => setEditing(item)}>
                    Edit
                  </button>
                  {item.status === 'approved' && !item.hidden_by_admin && (
                    <button type="button" className="tourist-link-button" disabled={busy === `xp-${item.id}`} onClick={() => void toggleActive(item)}>
                      {item.is_active ? 'Pause' : 'Resume'}
                    </button>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}

      {history.length > 0 && (
        <>
          <h2 className="destination-section-title">Past requests</h2>
          <div className="trip-list">{history.map(bookingRow)}</div>
        </>
      )}
    </div>
  )
}
