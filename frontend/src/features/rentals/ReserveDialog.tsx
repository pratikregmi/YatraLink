import { useEffect, useRef, useState, type FormEvent } from 'react'
import { createPortal } from 'react-dom'

import { getApiErrorMessage } from '../../lib/api'
import { formatRupees, KIND_ICON, reserveVehicle, type Reservation, type Vehicle } from './api'
import '../rides/rides.css'
import './rentals.css'

type ReserveDialogProps = {
  vehicle: Vehicle
  onClose: () => void
  onReserved: (reservation: Reservation) => void
}

function isoDay(offset: number) {
  const day = new Date()
  day.setDate(day.getDate() + offset)
  return `${day.getFullYear()}-${String(day.getMonth() + 1).padStart(2, '0')}-${String(day.getDate()).padStart(2, '0')}`
}

function daysBetween(first: string, last: string) {
  if (!first || !last) return 0
  const diff = (Date.parse(`${last}T00:00:00Z`) - Date.parse(`${first}T00:00:00Z`)) / 86_400_000
  return Number.isFinite(diff) && diff >= 0 ? diff + 1 : 0
}

export function ReserveDialog({ vehicle, onClose, onReserved }: ReserveDialogProps) {
  const [firstDay, setFirstDay] = useState(() => isoDay(1))
  const [lastDay, setLastDay] = useState(() => isoDay(2))
  const [notes, setNotes] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [done, setDone] = useState<Reservation | null>(null)
  const closeRef = useRef<HTMLButtonElement>(null)
  const onCloseRef = useRef(onClose)
  useEffect(() => {
    onCloseRef.current = onClose
  }, [onClose])

  useEffect(() => {
    closeRef.current?.focus()
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onCloseRef.current()
    }
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    window.addEventListener('keydown', onKey)
    return () => {
      document.body.style.overflow = previousOverflow
      window.removeEventListener('keydown', onKey)
    }
  }, [])

  const days = daysBetween(firstDay, lastDay)
  const total = days * Number(vehicle.daily_rate)

  // Blocks a second submit before React has re-rendered the disabled button.
  const sending = useRef(false)

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (sending.current) return
    if (days < 1) {
      setError('The last day must be on or after the first day.')
      return
    }
    sending.current = true
    setSaving(true)
    setError('')
    try {
      const reservation = await reserveVehicle({ vehicle_id: vehicle.id, first_day: firstDay, last_day: lastDay, notes })
      setDone(reservation)
      onReserved(reservation)
    } catch (submitError) {
      setError(getApiErrorMessage(submitError, 'Could not send your request.'))
    } finally {
      sending.current = false
      setSaving(false)
    }
  }

  return createPortal(
    <div
      className="ride-backdrop"
      onClick={(event) => {
        if (event.target === event.currentTarget) onCloseRef.current()
      }}
    >
      <div className="ride-dialog reserve-dialog" role="dialog" aria-modal="true" aria-labelledby="reserve-dialog-title">
        <header className="ride-dialog-head">
          <div>
            <span className="ride-eyebrow">
              {KIND_ICON[vehicle.kind]} Reserve a {vehicle.kind_label.toLowerCase()}
            </span>
            <h2 id="reserve-dialog-title">{vehicle.title}</h2>
            <p>
              {vehicle.owner.name} · pick-up in {vehicle.pickup_area}, {vehicle.destination.name}
            </p>
          </div>
          <button ref={closeRef} type="button" className="ride-close" onClick={() => onCloseRef.current()} aria-label="Close">
            ×
          </button>
        </header>

        {done ? (
          <div className="reserve-done" role="status">
            <span aria-hidden="true">✓</span>
            <strong>Request sent to {vehicle.owner.name}</strong>
            <p>
              They’ll accept or decline it, and you’ll get an email either way. Nothing is charged through YatraOne: you pay the
              owner directly at pick-up.
            </p>
            <button type="button" className="tourist-primary" onClick={() => onCloseRef.current()}>
              Done
            </button>
          </div>
        ) : (
          <form className="reserve-form" onSubmit={(event) => void submit(event)}>
            <div className="reserve-dates">
              <label>
                <span>First day</span>
                <input type="date" required min={isoDay(0)} value={firstDay} onChange={(event) => setFirstDay(event.target.value)} />
              </label>
              <label>
                <span>Last day</span>
                <input type="date" required min={firstDay || isoDay(0)} value={lastDay} onChange={(event) => setLastDay(event.target.value)} />
              </label>
            </div>
            <label className="reserve-notes">
              <span>Message to the owner (optional)</span>
              <textarea
                rows={3}
                maxLength={1000}
                value={notes}
                onChange={(event) => setNotes(event.target.value)}
                placeholder="Arrival time, licence type, helmet sizes…"
              />
            </label>

            <div className="reserve-total" aria-live="polite">
              <span>
                {formatRupees(vehicle.daily_rate)} × {days || 0} day{days === 1 ? '' : 's'}
              </span>
              <strong>{days ? formatRupees(total) : '—'}</strong>
            </div>
            <p className="reserve-fineprint">
              The owner’s own rate. You pay them directly at pick-up; YatraOne takes no payment.
              {vehicle.with_driver ? ' A driver comes with this vehicle.' : ' Bring a valid driving licence.'}
            </p>

            {error && <p className="ride-error" role="alert">{error}</p>}
            <button type="submit" className="tourist-primary reserve-submit" disabled={saving}>
              {saving ? 'Sending…' : 'Send reservation request'}
            </button>
          </form>
        )}
      </div>
    </div>,
    document.body,
  )
}
