import { useEffect, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { formatDay } from '../explore/labels'
import { listMyAvailability, setAvailability, type AvailabilityDay } from './api'

function todayIso() {
  return new Date().toISOString().slice(0, 10)
}

export function GuideAvailability() {
  const [days, setDays] = useState<AvailabilityDay[]>([])
  const [day, setDay] = useState('')
  const [note, setNote] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [today] = useState(todayIso)

  const load = () => {
    listMyAvailability()
      .then((data) => setDays(data.filter((item) => item.is_blocked && item.day >= todayIso()).sort((a, b) => a.day.localeCompare(b.day))))
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load your calendar.')))
  }

  useEffect(load, [])

  const block = async (event: FormEvent) => {
    event.preventDefault()
    if (!day) return setError('Choose a day.')
    setBusy(true)
    setError('')
    try {
      await setAvailability(day, true, note)
      setDay('')
      setNote('')
      load()
    } catch (blockError) {
      setError(getApiErrorMessage(blockError, 'Could not block this day.'))
    } finally {
      setBusy(false)
    }
  }

  const unblock = async (item: AvailabilityDay) => {
    try {
      await setAvailability(item.day, false)
      load()
    } catch (unblockError) {
      setError(getApiErrorMessage(unblockError, 'Could not update this day.'))
    }
  }

  return (
    <div className="dashboard-panel">
      <p className="booking-note">Block days you can’t work. Travelers can’t request you on blocked days.</p>
      <form className="verification-input" onSubmit={(event) => void block(event)}>
        <input type="date" min={today} value={day} onChange={(event) => setDay(event.target.value)} aria-label="Day to block" />
        <input value={note} maxLength={255} placeholder="Private note (optional)" onChange={(event) => setNote(event.target.value)} />
        <button type="submit" className="tourist-primary" disabled={busy}>Block day</button>
      </form>
      {error && <p className="explore-error" role="alert">{error}</p>}
      {days.length === 0 ? (
        <p className="booking-note">No blocked days coming up. You’re open for requests.</p>
      ) : (
        <ul className="availability-list">
          {days.map((item) => (
            <li key={item.id}>
              <span>
                <strong>{formatDay(`${item.day}T00:00:00Z`)}</strong>
                {item.note && <small> · {item.note}</small>}
              </span>
              <button type="button" className="tourist-link-button" onClick={() => void unblock(item)}>Unblock</button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
