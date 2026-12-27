import { useCallback, useEffect, useState, type FormEvent, type ReactNode } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { formatSavedAt, getSavedPlan, isNetworkError, isOffline, removeSavedPlan, savePlanOffline } from '../../lib/offline'
import '../../components/offline/offline.css'
import { listCommunities } from '../cultures/api'
import { getStayGuide } from '../stays/api'
import { getDestinationTravelInfo } from '../travel/api'
import { useAuth } from '../../lib/auth'
import { getDestination, listMyBookings, type Booking } from '../explore/api'
import { BOOKING_STATUS_LABELS } from '../explore/labels'
import { TouristShell } from '../explore/TouristShell'
import { listReservations, RENTAL_STATUS_LABELS, type Reservation } from '../rentals/api'
import {
  addPlanItem,
  clearCopyNotice,
  dayDate,
  deletePlan,
  formatPlanDate,
  getPlan,
  itemPath,
  itemPhoto,
  KIND_ICON,
  KIND_LABEL,
  movePlanItem,
  readCopyNotice,
  removePlanItem,
  updatePlan,
  updatePlanItem,
  type Plan,
  type PlanItem,
} from './api'
import { PlanPermits } from '../travel/PlanPermits'
import { PlanSafety } from '../travel/PlanSafety'
import { SharePlan } from './SharePlan'
import './trips.css'

type PlanPageProps = {
  planId: number
  navigate: (path: string) => void
  onRequireLogin: () => void
}

type DayBooking = { key: string; icon: string; label: string; status: string }

type SavedPlanCopy = { plan: Plan; bookings: Booking[]; reservations: Reservation[] }

// Destinations whose pages were already fetched once this session, so the service worker keeps them.
const warmed = new Set<string>()

/** Fetch a destination's public pages once, so they open offline later on the trip. */
function warmDestination(slug: string) {
  if (warmed.has(slug) || isOffline()) return
  warmed.add(slug)
  const ignore = () => undefined
  void getDestination(slug).catch(ignore)
  void getDestinationTravelInfo(slug).catch(ignore)
  void getStayGuide({ destination: slug }).catch(ignore)
  void listCommunities(slug).catch(ignore)
}

const ACTIVE = new Set(['requested', 'accepted'])

/** Guide bookings and rentals that cover a calendar day. Guide bookings end on an exclusive date. */
function bookingsOn(day: string, bookings: Booking[], reservations: Reservation[]): DayBooking[] {
  const found: DayBooking[] = []
  for (const booking of bookings) {
    if (!ACTIVE.has(booking.status)) continue
    // Both are stored as UTC midnights; compare the date part as sent, without local time zones.
    const first = booking.start_date.slice(0, 10)
    const end = booking.end_date.slice(0, 10)
    if (day >= first && day < end) {
      found.push({
        key: `b${booking.id}`,
        icon: '🧭',
        label: `Guide: ${booking.provider_name || 'your guide'}`,
        status: BOOKING_STATUS_LABELS[booking.status],
      })
    }
  }
  for (const reservation of reservations) {
    if (!ACTIVE.has(reservation.status)) continue
    if (day >= reservation.first_day && day <= reservation.last_day) {
      found.push({
        key: `r${reservation.id}`,
        icon: '🛵',
        label: `Rental: ${reservation.vehicle.title}`,
        status: RENTAL_STATUS_LABELS[reservation.status],
      })
    }
  }
  return found
}

type ItemRowProps = {
  item: PlanItem
  plan: Plan
  first: boolean
  last: boolean
  busy: boolean
  navigate: (path: string) => void
  onChange: (action: () => Promise<Plan>) => void
}

function ItemRow({ item, plan, first, last, busy, navigate, onChange }: ItemRowProps) {
  const [editing, setEditing] = useState(false)
  const [note, setNote] = useState(item.note)
  const photo = itemPhoto(item)
  const path = itemPath(item)
  const isNote = item.kind === 'note'
  const title = isNote ? item.note : item.target?.title ?? 'No longer listed'

  const saveNote = (event: FormEvent) => {
    event.preventDefault()
    onChange(() => updatePlanItem(plan.id, item.id, { note }))
    setEditing(false)
  }

  return (
    <li className={`plan-item plan-item--${item.kind}${item.available ? '' : ' plan-item--gone'}`}>
      <span className="plan-item-thumb" aria-hidden="true">
        {photo ? <img src={photo.src} alt="" loading="lazy" decoding="async" /> : KIND_ICON[item.kind]}
      </span>
      <div className="plan-item-body">
        <span className="plan-item-kind">{KIND_LABEL[item.kind]}</span>
        {isNote ? (
          !editing && <p className="plan-item-note-text">{title}</p>
        ) : path ? (
          <button type="button" className="plan-item-title" onClick={() => navigate(path)}>{title}</button>
        ) : (
          <span className="plan-item-title">{title}</span>
        )}
        {!isNote && item.target?.subtitle && <span className="plan-item-subtitle">{item.target.subtitle}</span>}
        {!item.available && <span className="plan-item-subtitle">This listing isn’t on YatraOne any more. You can remove it.</span>}
        {!isNote && item.note && !editing && <p className="plan-item-note">“{item.note}”</p>}
        {editing && (
          <form className="plan-item-note-form" onSubmit={saveNote}>
            <textarea
              autoFocus
              rows={2}
              maxLength={500}
              value={note}
              aria-label={`Note for ${title}`}
              onChange={(event) => setNote(event.target.value)}
            />
            <div>
              <button type="submit" className="tourist-primary" disabled={isNote && !note.trim()}>Save</button>
              <button
                type="button"
                className="tourist-link-button"
                onClick={() => {
                  setNote(item.note)
                  setEditing(false)
                }}
              >
                Cancel
              </button>
            </div>
          </form>
        )}
      </div>
      <div className="plan-item-controls">
        <select
          aria-label={`Day for ${title}`}
          value={item.day ?? ''}
          disabled={busy}
          onChange={(event) => {
            const value = event.target.value
            onChange(() => updatePlanItem(plan.id, item.id, { day: value ? Number(value) : null }))
          }}
        >
          <option value="">Ideas</option>
          {Array.from({ length: plan.day_count }, (_, index) => index + 1).map((day) => (
            <option key={day} value={day}>Day {day}</option>
          ))}
        </select>
        <div className="plan-item-buttons">
          {!editing && (
            <button type="button" disabled={busy} aria-label={`${item.note ? 'Edit note for' : 'Add a note to'} ${title}`} onClick={() => {
                setNote(item.note)
                setEditing(true)
              }}>
              ✎
            </button>
          )}
          <button type="button" disabled={busy || first} aria-label={`Move ${title} up`} onClick={() => onChange(() => movePlanItem(plan.id, item.id, 'up'))}>
            ↑
          </button>
          <button type="button" disabled={busy || last} aria-label={`Move ${title} down`} onClick={() => onChange(() => movePlanItem(plan.id, item.id, 'down'))}>
            ↓
          </button>
          <button type="button" disabled={busy} aria-label={`Remove ${title}`} onClick={() => onChange(() => removePlanItem(plan.id, item.id))}>
            ✕
          </button>
        </div>
      </div>
    </li>
  )
}

function AddNote({ plan, day, busy, onChange }: { plan: Plan; day: number | null; busy: boolean; onChange: ItemRowProps['onChange'] }) {
  const [open, setOpen] = useState(false)
  const [text, setText] = useState('')

  if (!open) {
    return (
      <button type="button" className="plan-add-note" onClick={() => setOpen(true)}>
        ＋ Add a note
      </button>
    )
  }

  return (
    <form
      className="plan-item-note-form plan-item-note-form--new"
      onSubmit={(event) => {
        event.preventDefault()
        if (!text.trim()) return
        onChange(() => addPlanItem(plan.id, { kind: 'note', note: text, day }))
        setText('')
        setOpen(false)
      }}
    >
      <textarea
        autoFocus
        rows={2}
        maxLength={500}
        value={text}
        placeholder="e.g. Early bus to Pokhara, buy a local SIM"
        aria-label={day ? `Note for day ${day}` : 'Note for your ideas'}
        onChange={(event) => setText(event.target.value)}
      />
      <div>
        <button type="submit" className="tourist-primary" disabled={busy || !text.trim()}>Add note</button>
        <button type="button" className="tourist-link-button" onClick={() => setOpen(false)}>Cancel</button>
      </div>
    </form>
  )
}

export function PlanPage({ planId, navigate, onRequireLogin }: PlanPageProps) {
  const { user } = useAuth()
  // Signed out because the session could not be renewed offline: the saved copy still opens.
  const [initialCopy] = useState(() => (!user && isOffline() ? getSavedPlan<SavedPlanCopy>(planId) : null))
  const [plan, setPlan] = useState<Plan | null>(initialCopy?.data.plan ?? null)
  const [missing, setMissing] = useState(false)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [bookings, setBookings] = useState<Booking[]>(initialCopy?.data.bookings ?? [])
  const [reservations, setReservations] = useState<Reservation[]>(initialCopy?.data.reservations ?? [])
  const [title, setTitle] = useState(initialCopy?.data.plan.title ?? '')
  const [notes, setNotes] = useState(initialCopy?.data.plan.notes ?? '')
  const [renaming, setRenaming] = useState(false)
  const [sharing, setSharing] = useState(false)
  // Set when showing the copy saved on this device because the network is unavailable.
  const [offlineCopy, setOfflineCopy] = useState<string | null>(initialCopy?.savedAt ?? null)
  // Set once, right after copying someone's shared plan.
  const [copyNotice, setCopyNotice] = useState(() => readCopyNotice(planId))

  useEffect(() => {
    if (copyNotice) clearCopyNotice()
  }, [copyNotice])

  const show = useCallback((next: Plan) => {
    setPlan(next)
    setTitle(next.title)
    setNotes(next.notes)
  }, [])

  const openSavedCopy = useCallback(
    (userId: number) => {
      const saved = getSavedPlan<SavedPlanCopy>(planId, userId)
      if (!saved) return false
      show(saved.data.plan)
      setBookings(saved.data.bookings)
      setReservations(saved.data.reservations)
      setOfflineCopy(saved.savedAt)
      return true
    },
    [planId, show],
  )

  useEffect(() => {
    if (!user) return
    getPlan(planId)
      .then((next) => {
        show(next)
        setOfflineCopy(null)
      })
      .catch((loadError) => {
        if ((loadError as { response?: { status?: number } }).response?.status === 404) {
          removeSavedPlan(planId)
          setMissing(true)
        } else if (!(isNetworkError(loadError) && openSavedCopy(user.id))) {
          setError(getApiErrorMessage(loadError, 'Could not load this plan.'))
        }
      })
    if (user.role === 'TOURIST') {
      // Bookings only add context to the days; the plan works without them.
      listMyBookings().then(setBookings).catch(() => setBookings([]))
      listReservations().then(setReservations).catch(() => setReservations([]))
    }
  }, [user, planId, show, openSavedCopy])

  // Keep a copy on this device, so the plan opens on the trail without a connection.
  useEffect(() => {
    if (!user || !plan || offlineCopy) return
    savePlanOffline<SavedPlanCopy>(user.id, plan.id, { plan, bookings, reservations })
  }, [user, plan, bookings, reservations, offlineCopy])

  const destinationKey = (plan?.items ?? [])
    .filter((item) => item.kind === 'destination' && item.available)
    .map((item) => item.ref)
    .join(',')

  useEffect(() => {
    if (!destinationKey || offlineCopy) return
    destinationKey.split(',').forEach(warmDestination)
  }, [destinationKey, offlineCopy])

  const change = (action: () => Promise<Plan>) => {
    setBusy(true)
    setError('')
    action()
      .then(show)
      .catch((changeError) => setError(getApiErrorMessage(changeError, 'Could not save that change.')))
      .finally(() => setBusy(false))
  }

  const shell = (children: ReactNode) => (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="trips">
      <section className="plan-page">{children}</section>
    </TouristShell>
  )

  if (!user && !offlineCopy) {
    return shell(
      <div className="guides-locked guides-locked--page">
        <span aria-hidden="true">🔒</span>
        <div>
          <strong>Log in to see your trip plan</strong>
          <p>Trip plans are private to the traveler who made them.</p>
        </div>
        <button type="button" className="tourist-primary" onClick={onRequireLogin}>Log in</button>
      </div>,
    )
  }

  if (missing) {
    return shell(
      <div className="explore-empty">
        <strong>This trip plan isn’t available.</strong>
        <p>It may have been deleted, or it belongs to another account.</p>
        <button type="button" className="tourist-primary" onClick={() => navigate('/trips')}>Back to my trips</button>
      </div>,
    )
  }

  if (!plan) {
    return shell(
      <>
        {error && <p className="explore-error" role="alert">{error}</p>}
        {!error && <div className="explore-skeleton-grid">{[0, 1, 2].map((key) => <span key={key} />)}</div>}
      </>,
    )
  }

  const readOnly = offlineCopy !== null
  const locked = busy || readOnly

  const groups = Array.from({ length: plan.day_count }, (_, index) => index + 1).map((day) => ({
    day,
    items: plan.items.filter((item) => item.day === day),
  }))
  const ideas = plan.items.filter((item) => item.day === null)
  const places = [
    ...new Map(
      plan.items
        .filter((item) => item.kind === 'destination' && item.target)
        .map((item) => [item.ref, item.target?.title ?? item.ref] as const),
    ),
  ]

  const renameIfChanged = () => {
    const next = title.trim()
    if (next && next !== plan.title) change(() => updatePlan(plan.id, { title: next }))
    else setTitle(plan.title)
    setRenaming(false)
  }

  const remove = async () => {
    if (!window.confirm(`Delete “${plan.title}”? Everything saved in it will be removed.`)) return
    setBusy(true)
    try {
      await deletePlan(plan.id)
      removeSavedPlan(plan.id)
      navigate('/trips')
    } catch (deleteError) {
      setError(getApiErrorMessage(deleteError, 'Could not delete this plan.'))
      setBusy(false)
    }
  }

  const list = (items: PlanItem[]) => (
    <ol className="plan-items">
      {items.map((item, index) => (
        <ItemRow
          key={item.id}
          item={item}
          plan={plan}
          first={index === 0}
          last={index === items.length - 1}
          busy={locked}
          navigate={navigate}
          onChange={change}
        />
      ))}
    </ol>
  )

  return shell(
    <>
      <nav className="plan-breadcrumb" aria-label="Breadcrumb">
        <button type="button" onClick={() => navigate('/trips')}>My trips</button>
        <span aria-hidden="true">/</span>
        <span>{plan.title}</span>
      </nav>

      <header className="plan-header">
        <div className="plan-header-main">
          <span className="explore-eyebrow">Trip plan</span>
          {renaming ? (
            <input
              autoFocus
              className="plan-title-input"
              value={title}
              maxLength={120}
              aria-label="Trip name"
              onChange={(event) => setTitle(event.target.value)}
              onBlur={renameIfChanged}
              onKeyDown={(event) => {
                if (event.key === 'Enter') event.currentTarget.blur()
                if (event.key === 'Escape') {
                  setTitle(plan.title)
                  setRenaming(false)
                }
              }}
            />
          ) : (
            <h1 className="plan-title">
              {plan.title}
              {!readOnly && (
                <button type="button" className="plan-rename" onClick={() => setRenaming(true)}>
                  ✎ Rename
                </button>
              )}
            </h1>
          )}
          <span className="plan-header-meta">
            {plan.start_date
              ? `${formatPlanDate(plan.start_date, true)} – ${formatPlanDate(dayDate(plan, plan.day_count) ?? plan.start_date, true)}`
              : 'No dates yet'}
            {' · '}
            {plan.items.length} saved
          </span>
        </div>
        <div className="plan-header-controls">
          <label>
            <span>Start date</span>
            <input
              type="date"
              value={plan.start_date ?? ''}
              disabled={locked}
              onChange={(event) => change(() => updatePlan(plan.id, { start_date: event.target.value || null }))}
            />
          </label>
          <label>
            <span>Days</span>
            <select
              value={plan.day_count}
              disabled={locked}
              onChange={(event) => change(() => updatePlan(plan.id, { day_count: Number(event.target.value) }))}
            >
              {Array.from({ length: 30 }, (_, index) => index + 1).map((value) => (
                <option key={value} value={value}>{value}</option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className={`plan-share-toggle${plan.share_token ? ' is-on' : ''}`}
            aria-expanded={sharing}
            aria-controls="plan-share-panel"
            onClick={() => setSharing((open) => !open)}
          >
            🔗 {plan.share_token ? 'Shared' : 'Share'}
          </button>
          {!readOnly && (
            <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={busy} onClick={() => void remove()}>
              Delete plan
            </button>
          )}
        </div>
      </header>

      {sharing && (
        <div id="plan-share-panel">
          <SharePlan plan={plan} disabled={readOnly} onChange={show} onClose={() => setSharing(false)} />
        </div>
      )}

      {copyNotice && plan && !offlineCopy && (
        <div className="plan-copy-note" role="status">
          <span aria-hidden="true">📋</span>
          <p>
            <strong>This is your copy of {copyNotice.from}’s plan.</strong> Change anything you like. Their plan stays as it is, and yours is private until you share it.
            {copyNotice.datesDropped
              ? ' Their dates have passed, so pick your own start date above.'
              : plan.start_date
                ? ' It has the same dates as theirs. Change them above if you’re going at another time.'
                : ''}
            {copyNotice.skipped > 0 &&
              ` ${copyNotice.skipped} listing${copyNotice.skipped === 1 ? ' is' : 's are'} no longer on YatraOne, so ${copyNotice.skipped === 1 ? 'it was' : 'they were'} left out.`}
          </p>
          <button type="button" className="tourist-link-button" onClick={() => setCopyNotice(null)}>
            Dismiss
          </button>
        </div>
      )}

      {offlineCopy && (
        <p className="offline-copy-note" role="status">
          <span aria-hidden="true">📴</span>
          <strong>Saved copy from {formatSavedAt(offlineCopy)}.</strong> You can read it offline. Changes need a connection.
        </p>
      )}

      {error && <p className="explore-error" role="alert">{error}</p>}

      <div className="plan-layout">
        <div className="plan-days">
          {groups.map(({ day, items }) => {
            const date = dayDate(plan, day)
            const booked = date ? bookingsOn(date, bookings, reservations) : []
            return (
              <section className="plan-day" key={day} aria-labelledby={`plan-day-${day}`}>
                <h2 id={`plan-day-${day}`}>
                  Day {day}
                  {date && <small>{formatPlanDate(date, true)}</small>}
                </h2>
                {booked.length > 0 && (
                  <ul className="plan-day-bookings" aria-label={`Bookings on day ${day}`}>
                    {booked.map((entry) => (
                      <li key={entry.key}>
                        <span aria-hidden="true">{entry.icon}</span> {entry.label}
                        <em>{entry.status}</em>
                      </li>
                    ))}
                  </ul>
                )}
                {items.length > 0 ? list(items) : booked.length === 0 && <p className="plan-day-empty">Nothing planned yet. Move an idea here, or add a note.</p>}
                {!readOnly && <AddNote plan={plan} day={day} busy={busy} onChange={change} />}
              </section>
            )
          })}
        </div>

        <aside className="plan-side">
          <section className="plan-ideas" aria-labelledby="plan-ideas-title">
            <h2 id="plan-ideas-title">Ideas <small>{ideas.length}</small></h2>
            <p>Things you saved but haven’t put on a day yet.</p>
            {ideas.length > 0 ? list(ideas) : <p className="plan-day-empty">Use “Add to trip” on any place, stay, guide, rental or culture page.</p>}
            {!readOnly && <AddNote plan={plan} day={null} busy={busy} onChange={change} />}
          </section>

          <PlanPermits destinations={places.map(([slug]) => slug)} navigate={navigate} />
          <PlanSafety destinations={places.map(([slug]) => slug)} navigate={navigate} />

          <section className="plan-find" aria-labelledby="plan-find-title">
            <h2 id="plan-find-title">Find more to add</h2>
            {places.length > 0 && (
              <ul className="plan-find-places">
                {places.map(([slug, name]) => (
                  <li key={slug}>
                    <strong>{name}</strong>
                    <span>
                      <button type="button" onClick={() => navigate(`/explore/${slug}#guides`)}>Guides</button>
                      <button type="button" onClick={() => navigate(`/stays?destination=${slug}`)}>Stays</button>
                      <button type="button" onClick={() => navigate(`/rentals?destination=${slug}`)}>Rentals</button>
                      <button type="button" onClick={() => navigate(`/food?destination=${slug}`)}>Food</button>
                    </span>
                  </li>
                ))}
              </ul>
            )}
            <div className="plan-find-links">
              <button type="button" onClick={() => navigate('/explore')}>📍 Destinations</button>
              <button type="button" onClick={() => navigate('/stays')}>🛏️ Stays</button>
              <button type="button" onClick={() => navigate('/rentals')}>🛵 Rentals</button>
              <button type="button" onClick={() => navigate('/cultures')}>🎎 Culture</button>
              <button type="button" onClick={() => navigate('/food')}>🍲 Food</button>
            </div>
          </section>

          <section className="plan-notes" aria-labelledby="plan-notes-title">
            <h2 id="plan-notes-title">Trip notes</h2>
            <textarea
              rows={5}
              maxLength={2000}
              value={notes}
              placeholder="Packing list, permits to get, people to call…"
              aria-labelledby="plan-notes-title"
              readOnly={readOnly}
              onChange={(event) => setNotes(event.target.value)}
              onBlur={() => {
                if (notes !== plan.notes) change(() => updatePlan(plan.id, { notes }))
              }}
            />
            {!readOnly && <small>Saved when you click away.</small>}
          </section>
        </aside>
      </div>
    </>,
  )
}
