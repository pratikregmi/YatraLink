import { useCallback, useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { formatDay } from '../explore/labels'
import { formatRupees, KIND_ICON, listReservations, RENTAL_STATUS_LABELS, setReservationStatus, type Reservation } from './api'
import './rentals.css'

/** The traveler's vehicle reservations, shown on My trips. */
export function TripRentals({ navigate }: { navigate: (path: string) => void }) {
  const [reservations, setReservations] = useState<Reservation[] | null>(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<number | null>(null)

  const load = useCallback(() => {
    listReservations()
      .then((data) => {
        setReservations(data)
        setError('')
      })
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load your rentals.')))
  }, [])

  useEffect(() => {
    load()
  }, [load])

  const cancel = async (item: Reservation) => {
    if (!window.confirm(`Cancel your ${item.vehicle.title} rental with ${item.owner.name}?`)) return
    setBusy(item.id)
    try {
      await setReservationStatus(item.id, 'cancelled')
      load()
    } catch (cancelError) {
      setError(getApiErrorMessage(cancelError, 'Could not cancel this rental.'))
    } finally {
      setBusy(null)
    }
  }

  return (
    <section className="trip-rentals" aria-labelledby="trip-rentals-title">
      <div className="destination-stays-heading">
        <h2 id="trip-rentals-title" className="destination-section-title">
          Bike and car rentals
        </h2>
        <button type="button" className="tourist-link-button" onClick={() => navigate('/rentals')}>
          Rent a vehicle →
        </button>
      </div>
      {error && (
        <p className="explore-error" role="alert">
          {error}
        </p>
      )}
      {reservations !== null && reservations.length === 0 && (
        <p className="booking-note">No rentals yet. Reserve a scooter, motorbike, car or jeep from a local owner.</p>
      )}
      {reservations && reservations.length > 0 && (
        <div className="trip-list">
          {reservations.map((item) => (
            <article className="trip-card" key={item.id}>
              <span className="guide-card-avatar" aria-hidden="true">{KIND_ICON[item.vehicle.kind]}</span>
              <div className="trip-card-body">
                <div className="trip-card-top">
                  <strong className="trip-guide-link">{item.vehicle.title}</strong>
                  <span className={`trip-status trip-status--${item.status}`}>{RENTAL_STATUS_LABELS[item.status]}</span>
                </div>
                <span className="trip-card-meta">
                  {formatDay(item.first_day)} – {formatDay(item.last_day)} · {item.days} day{item.days === 1 ? '' : 's'} ·{' '}
                  {formatRupees(item.price_snapshot)} to pay {item.owner.name} at pick-up
                </span>
                <span className="trip-card-meta">
                  📍 Pick-up: {item.vehicle.pickup_area}, {item.vehicle.destination.name}
                  {item.vehicle.with_driver ? ' · with driver' : ''}
                </span>
                {(item.status === 'requested' || item.status === 'accepted') && (
                  <div className="trip-actions">
                    <button
                      type="button"
                      className="tourist-link-button tourist-link-button--danger"
                      disabled={busy === item.id}
                      onClick={() => void cancel(item)}
                    >
                      Cancel rental
                    </button>
                  </div>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </section>
  )
}
