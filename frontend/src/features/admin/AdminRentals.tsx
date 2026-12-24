import { useCallback, useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { TRUST_LABELS, formatDay } from '../explore/labels'
import { KIND_ICON, formatRupees, listReservations, setReservationStatus, type RentalStatus, type Reservation } from '../rentals/api'
import { listAdminVehicles, setVehicleHidden, type AdminVehicle } from './api'

type View = 'vehicles' | 'reservations'

const STATUS_PILL: Record<RentalStatus, string> = {
  requested: 'admin-pill admin-pill--warn',
  accepted: 'admin-pill admin-pill--ok',
  completed: 'admin-pill admin-pill--ok',
  declined: 'admin-pill admin-pill--bad',
  cancelled: 'admin-pill admin-pill--bad',
}

const STATUS_NAMES: Record<RentalStatus, string> = {
  requested: 'Requested',
  accepted: 'Confirmed',
  completed: 'Returned',
  declined: 'Declined',
  cancelled: 'Cancelled',
}

function visibility(vehicle: AdminVehicle): { label: string; pill: string } {
  if (vehicle.hidden_by_admin) return { label: 'hidden by admin', pill: 'admin-pill admin-pill--bad' }
  if (!vehicle.is_active) return { label: 'switched off by owner', pill: 'admin-pill' }
  if (vehicle.owner_status !== 'approved') return { label: `owner ${vehicle.owner_status}`, pill: 'admin-pill admin-pill--warn' }
  return { label: 'listed', pill: 'admin-pill admin-pill--ok' }
}

export function AdminRentals({ onChanged }: { onChanged: () => void }) {
  const [view, setView] = useState<View>('vehicles')
  const [vehicles, setVehicles] = useState<AdminVehicle[] | null>(null)
  const [reservations, setReservations] = useState<Reservation[] | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<string | null>(null)

  const load = useCallback(() => {
    listAdminVehicles()
      .then(setVehicles)
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load vehicles.')))
    listReservations()
      .then(setReservations)
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load reservations.')))
  }, [])

  useEffect(load, [load])

  const toggle = async (vehicle: AdminVehicle) => {
    const hide = !vehicle.hidden_by_admin
    if (hide && !window.confirm(`Hide “${vehicle.title}” from travelers? The owner can’t switch it back on.`)) return
    setBusy(`vehicle-${vehicle.id}`)
    setError('')
    try {
      await setVehicleHidden(vehicle.id, hide)
      load()
      onChanged()
    } catch (toggleError) {
      setError(getApiErrorMessage(toggleError, 'Could not update this vehicle.'))
    } finally {
      setBusy(null)
    }
  }

  const cancel = async (reservation: Reservation) => {
    if (!window.confirm(`Cancel ${reservation.tourist_name}’s rental of ${reservation.vehicle.title}? Both sides get an email.`)) return
    setBusy(`reservation-${reservation.id}`)
    setError('')
    try {
      await setReservationStatus(reservation.id, 'cancelled')
      load()
      onChanged()
    } catch (cancelError) {
      setError(getApiErrorMessage(cancelError, 'Could not cancel this reservation.'))
    } finally {
      setBusy(null)
    }
  }

  const open = reservations?.filter((item) => item.status === 'requested' || item.status === 'accepted').length ?? 0

  return (
    <div className="dashboard-panel">
      <div className="admin-subtabs" role="tablist" aria-label="Rentals admin">
        <button type="button" role="tab" aria-selected={view === 'vehicles'} className={view === 'vehicles' ? 'is-active' : ''} onClick={() => setView('vehicles')}>
          Vehicles{vehicles ? ` (${vehicles.length})` : ''}
        </button>
        <button type="button" role="tab" aria-selected={view === 'reservations'} className={view === 'reservations' ? 'is-active' : ''} onClick={() => setView('reservations')}>
          Reservations{open ? ` (${open} open)` : ''}
        </button>
      </div>

      {error && <p className="explore-error" role="alert">{error}</p>}

      {view === 'vehicles' && (
        <>
          {vehicles && vehicles.length === 0 && (
            <div className="explore-empty">
              <strong>No vehicles listed yet.</strong>
              <p>Approved guides add bikes, scooters, cars and jeeps from their dashboard.</p>
            </div>
          )}
          {vehicles?.map((vehicle) => {
            const state = visibility(vehicle)
            return (
              <article className="admin-card" key={vehicle.id}>
                <div className="admin-card-top">
                  <div>
                    <h3>
                      <span aria-hidden="true">{KIND_ICON[vehicle.kind]}</span> {vehicle.title}
                    </h3>
                    <span className="admin-card-meta">
                      {vehicle.kind_label} · {vehicle.seats} seats{vehicle.with_driver ? ' · with driver' : ''} · {vehicle.pickup_area}, {vehicle.destination.name}
                    </span>
                  </div>
                  <div className="admin-pills">
                    <span className="admin-pill">{TRUST_LABELS[vehicle.trust_level]?.label ?? vehicle.trust_level}</span>
                    <span className={state.pill}>{state.label}</span>
                  </div>
                </div>
                <p className="admin-card-meta">
                  {formatRupees(vehicle.daily_rate)}/day · owner {vehicle.owner.name} ({vehicle.owner_email})
                  {vehicle.created_at ? ` · added ${formatDay(vehicle.created_at)}` : ''}
                </p>
                {vehicle.description && <p>{vehicle.description}</p>}
                <div className="admin-actions">
                  <button
                    type="button"
                    className={`tourist-link-button${vehicle.hidden_by_admin ? '' : ' tourist-link-button--danger'}`}
                    disabled={busy === `vehicle-${vehicle.id}`}
                    onClick={() => void toggle(vehicle)}
                  >
                    {vehicle.hidden_by_admin ? 'Allow listing again' : 'Hide from travelers'}
                  </button>
                </div>
              </article>
            )
          })}
        </>
      )}

      {view === 'reservations' && (
        <>
          {reservations && reservations.length === 0 && (
            <div className="explore-empty">
              <strong>No rental reservations yet.</strong>
            </div>
          )}
          {reservations && reservations.length > 0 && (
            <div className="admin-table-wrap">
              <table className="admin-table">
                <thead>
                  <tr>
                    <th>#</th>
                    <th>Vehicle</th>
                    <th>Traveler</th>
                    <th>Owner</th>
                    <th>Days</th>
                    <th>Total</th>
                    <th>Status</th>
                    <th />
                  </tr>
                </thead>
                <tbody>
                  {reservations.map((item) => (
                    <tr key={item.id}>
                      <td>{item.id}</td>
                      <td>
                        {KIND_ICON[item.vehicle.kind]} {item.vehicle.title}
                        <small className="admin-cell-note">{item.vehicle.destination.name}</small>
                      </td>
                      <td>{item.tourist_name}</td>
                      <td>{item.owner.name}</td>
                      <td>
                        {formatDay(item.first_day)} – {formatDay(item.last_day)}
                        <small className="admin-cell-note">{item.days} {item.days === 1 ? 'day' : 'days'}</small>
                      </td>
                      <td>{formatRupees(item.price_snapshot)}</td>
                      <td>
                        <span className={STATUS_PILL[item.status]}>{STATUS_NAMES[item.status]}</span>
                      </td>
                      <td>
                        {(item.status === 'requested' || item.status === 'accepted') && (
                          <button
                            type="button"
                            className="tourist-link-button tourist-link-button--danger"
                            disabled={busy === `reservation-${item.id}`}
                            onClick={() => void cancel(item)}
                          >
                            Cancel
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  )
}
