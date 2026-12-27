import { useCallback, useEffect, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { listDestinations, type DestinationSummary } from '../explore/api'
import { formatDay, initials } from '../explore/labels'
import {
  addVehicle,
  formatRupees,
  KIND_ICON,
  KIND_LABEL,
  listMyVehicles,
  listReservations,
  RENTAL_STATUS_LABELS,
  setReservationStatus,
  updateVehicle,
  type MyVehicle,
  type RentalStatus,
  type Reservation,
  type VehicleInput,
  type VehicleKind,
} from './api'
import './rentals.css'

const EMPTY: VehicleInput = {
  kind: 'scooter',
  title: '',
  description: '',
  seats: 2,
  transmission: 'automatic',
  with_driver: false,
  daily_rate: '',
  destination_slug: '',
  pickup_area: '',
  is_active: true,
}

const TWO_WHEELERS: VehicleKind[] = ['motorbike', 'scooter']

const CONFIRM: Partial<Record<RentalStatus, string>> = {
  declined: 'Decline this request? The traveler will be told by email.',
  cancelled: 'Cancel this confirmed rental? The traveler will be told by email.',
}

function toInput(vehicle: MyVehicle): VehicleInput {
  return {
    kind: vehicle.kind,
    title: vehicle.title,
    description: vehicle.description ?? '',
    seats: vehicle.seats,
    transmission: vehicle.transmission,
    with_driver: vehicle.with_driver,
    daily_rate: vehicle.daily_rate,
    destination_slug: vehicle.destination.slug,
    pickup_area: vehicle.pickup_area,
    is_active: vehicle.is_active,
  }
}

function VehicleForm({
  initial,
  destinations,
  onSave,
  onCancel,
}: {
  initial: VehicleInput
  destinations: DestinationSummary[]
  onSave: (input: VehicleInput) => Promise<void>
  onCancel: () => void
}) {
  const [form, setForm] = useState(initial)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const twoWheeler = TWO_WHEELERS.includes(form.kind)
  const set = <K extends keyof VehicleInput>(key: K, value: VehicleInput[K]) => setForm((current) => ({ ...current, [key]: value }))

  const changeKind = (kind: VehicleKind) =>
    setForm((current) => ({
      ...current,
      kind,
      seats: TWO_WHEELERS.includes(kind) ? Math.min(current.seats, 2) : Math.max(current.seats, 4),
      with_driver: TWO_WHEELERS.includes(kind) ? false : current.with_driver,
    }))

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    setSaving(true)
    setError('')
    try {
      await onSave({ ...form, description: form.description?.trim() || null })
    } catch (saveError) {
      setError(getApiErrorMessage(saveError, 'Could not save this vehicle.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="vehicle-form" onSubmit={(event) => void submit(event)}>
      <label>
        Type
        <select value={form.kind} onChange={(event) => changeKind(event.target.value as VehicleKind)}>
          {(Object.keys(KIND_LABEL) as VehicleKind[]).map((kind) => (
            <option key={kind} value={kind}>
              {KIND_ICON[kind]} {KIND_LABEL[kind]}
            </option>
          ))}
        </select>
      </label>
      <label>
        Make and model
        <input required minLength={3} maxLength={120} value={form.title} onChange={(event) => set('title', event.target.value)} placeholder="Honda Dio 110" />
      </label>
      <label>
        Daily rate (Rs)
        <input
          required
          type="number"
          min="1"
          max="99999999"
          step="1"
          inputMode="numeric"
          value={form.daily_rate}
          onChange={(event) => set('daily_rate', event.target.value)}
          placeholder="1500"
        />
      </label>
      <label>
        Seats
        <input
          required
          type="number"
          min={1}
          max={twoWheeler ? 2 : form.kind === 'car' ? 8 : 12}
          value={form.seats}
          onChange={(event) => set('seats', Number(event.target.value))}
        />
      </label>
      <label>
        Gears
        <select
          value={form.transmission ?? ''}
          onChange={(event) => set('transmission', (event.target.value || null) as VehicleInput['transmission'])}
        >
          <option value="">Not stated</option>
          <option value="manual">Manual</option>
          <option value="automatic">Automatic</option>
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
        Pick-up place
        <input
          required
          minLength={2}
          maxLength={160}
          value={form.pickup_area}
          onChange={(event) => set('pickup_area', event.target.value)}
          placeholder="Lakeside, near Barahi Chowk"
        />
      </label>
      <label className="vehicle-form-wide">
        Details travelers should know (optional)
        <textarea
          rows={3}
          maxLength={1000}
          value={form.description ?? ''}
          onChange={(event) => set('description', event.target.value)}
          placeholder="Helmets, fuel policy, licence needed, deposit…"
        />
      </label>
      {!twoWheeler && (
        <label className="vehicle-form-check">
          <input type="checkbox" checked={form.with_driver} onChange={(event) => set('with_driver', event.target.checked)} />
          Comes with a driver
        </label>
      )}
      <label className="vehicle-form-check">
        <input type="checkbox" checked={form.is_active} onChange={(event) => set('is_active', event.target.checked)} />
        Show to travelers
      </label>
      {error && (
        <p className="explore-error vehicle-form-wide" role="alert">
          {error}
        </p>
      )}
      <div className="vehicle-form-actions">
        <button type="submit" className="tourist-primary" disabled={saving}>
          {saving ? 'Saving…' : 'Save vehicle'}
        </button>
        <button type="button" className="tourist-link-button" onClick={onCancel}>
          Cancel
        </button>
      </div>
    </form>
  )
}

export function GuideVehicles({ approved }: { approved: boolean }) {
  const [vehicles, setVehicles] = useState<MyVehicle[] | null>(null)
  const [reservations, setReservations] = useState<Reservation[]>([])
  const [destinations, setDestinations] = useState<DestinationSummary[]>([])
  const [editing, setEditing] = useState<MyVehicle | 'new' | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<number | null>(null)
  const [today] = useState(() => new Date().toISOString().slice(0, 10))

  const load = useCallback(() => {
    Promise.all([listMyVehicles(), listReservations()])
      .then(([vehicleData, reservationData]) => {
        setVehicles(vehicleData)
        setReservations(reservationData)
        setError('')
      })
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load your vehicles.')))
  }, [])

  useEffect(() => {
    load()
    listDestinations()
      .then(setDestinations)
      .catch(() => setDestinations([]))
  }, [load])

  const save = async (input: VehicleInput) => {
    if (editing === 'new') await addVehicle(input)
    else if (editing) await updateVehicle(editing.id, input)
    setEditing(null)
    load()
  }

  const act = async (reservation: Reservation, status: RentalStatus) => {
    const text = CONFIRM[status]
    if (text && !window.confirm(text)) return
    setBusy(reservation.id)
    setError('')
    try {
      await setReservationStatus(reservation.id, status)
      load()
    } catch (actionError) {
      setError(getApiErrorMessage(actionError, 'Could not update this rental.'))
    } finally {
      setBusy(null)
    }
  }

  const pending = reservations.filter((item) => item.status === 'requested')
  const confirmed = reservations.filter((item) => item.status === 'accepted')
  const history = reservations.filter((item) => !pending.includes(item) && !confirmed.includes(item))

  const reservationRow = (item: Reservation) => {
    const over = item.last_day < today
    return (
      <article className="trip-card" key={item.id}>
        <span className="guide-card-avatar" aria-hidden="true">{initials(item.tourist_name)}</span>
        <div className="trip-card-body">
          <div className="trip-card-top">
            <strong className="trip-guide-link">{item.tourist_name}</strong>
            <span className={`trip-status trip-status--${item.status}`}>
              {item.status === 'requested' ? 'Needs your answer' : RENTAL_STATUS_LABELS[item.status]}
            </span>
          </div>
          <span className="trip-card-meta">
            {KIND_ICON[item.vehicle.kind]} {item.vehicle.title} · {formatDay(item.first_day)} – {formatDay(item.last_day)} ({item.days}{' '}
            day{item.days === 1 ? '' : 's'}) · {formatRupees(item.price_snapshot)}
          </span>
          {item.notes && <p className="trip-notes">“{item.notes}”</p>}
          <div className="trip-actions">
            {item.status === 'requested' && (
              <>
                <button type="button" className="tourist-primary" disabled={busy === item.id} onClick={() => void act(item, 'accepted')}>
                  Accept
                </button>
                <button
                  type="button"
                  className="tourist-link-button tourist-link-button--danger"
                  disabled={busy === item.id}
                  onClick={() => void act(item, 'declined')}
                >
                  Decline
                </button>
              </>
            )}
            {item.status === 'accepted' && (
              <>
                <button
                  type="button"
                  className="tourist-primary"
                  disabled={busy === item.id || !over}
                  title={over ? undefined : 'Available after the last day'}
                  onClick={() => void act(item, 'completed')}
                >
                  Mark as returned
                </button>
                {!over && <span className="booking-note">You can mark it returned after the last day.</span>}
                <button
                  type="button"
                  className="tourist-link-button tourist-link-button--danger"
                  disabled={busy === item.id}
                  onClick={() => void act(item, 'cancelled')}
                >
                  Cancel rental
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
      {!approved && (
        <p className="booking-note">Travelers see your vehicles once your profile is approved. You can add them now.</p>
      )}

      {pending.length > 0 && (
        <>
          <h2 className="destination-section-title">Rental requests ({pending.length})</h2>
          <div className="trip-list">{pending.map(reservationRow)}</div>
        </>
      )}
      {confirmed.length > 0 && (
        <>
          <h2 className="destination-section-title">Confirmed rentals</h2>
          <div className="trip-list">{confirmed.map(reservationRow)}</div>
        </>
      )}

      <div className="destination-stays-heading">
        <h2 className="destination-section-title">My vehicles</h2>
        {editing === null && (
          <button type="button" className="tourist-primary" onClick={() => setEditing('new')}>
            + Add a vehicle
          </button>
        )}
      </div>

      {editing !== null && (
        <VehicleForm
          key={editing === 'new' ? 'new' : editing.id}
          initial={editing === 'new' ? EMPTY : toInput(editing)}
          destinations={destinations}
          onSave={save}
          onCancel={() => setEditing(null)}
        />
      )}

      {vehicles !== null && vehicles.length === 0 && editing === null && (
        <div className="explore-empty">
          <strong>No vehicles yet.</strong>
          <p>Add a bike, scooter, car or jeep with your own daily rate. Travelers send you requests and you accept or decline.</p>
        </div>
      )}

      {vehicles && vehicles.length > 0 && (
        <div className="dashboard-list">
          {vehicles.map((vehicle) => (
            <div key={vehicle.id} className={vehicle.is_active ? 'my-vehicle' : 'my-vehicle my-vehicle--off'}>
              <div className="my-vehicle-main">
                <span className="vehicle-card-icon" aria-hidden="true">{KIND_ICON[vehicle.kind]}</span>
                <div>
                  <strong>{vehicle.title}</strong>
                  <small>
                    {formatRupees(vehicle.daily_rate)}/day · {vehicle.pickup_area}, {vehicle.destination.name}
                    {vehicle.hidden_by_admin ? ' · hidden by YatraOne (contact support)' : vehicle.is_active ? '' : ' · hidden'}
                  </small>
                </div>
              </div>
              <div className="my-vehicle-actions">
                <button type="button" className="tourist-link-button" onClick={() => setEditing(vehicle)}>
                  Edit
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {history.length > 0 && (
        <>
          <h2 className="destination-section-title">Rental history</h2>
          <div className="trip-list">{history.map(reservationRow)}</div>
        </>
      )}
    </div>
  )
}
