import { useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import type { Booking, BookingStatus } from '../explore/api'
import { BOOKING_STATUS_LABELS, CATEGORY_LABELS, formatDay, formatLastDay, formatRate } from '../explore/labels'
import { listAllBookings } from './api'

const STATUS_PILL: Record<BookingStatus, string> = {
  requested: 'admin-pill admin-pill--warn',
  accepted: 'admin-pill admin-pill--ok',
  completed: 'admin-pill admin-pill--ok',
  declined: 'admin-pill admin-pill--bad',
  cancelled: 'admin-pill admin-pill--bad',
}

const STATUS_NAMES: Record<BookingStatus, string> = {
  requested: 'Requested',
  accepted: 'Confirmed',
  completed: 'Completed',
  declined: 'Declined',
  cancelled: 'Cancelled',
}

export function AdminBookings() {
  const [bookings, setBookings] = useState<Booking[] | null>(null)
  const [status, setStatus] = useState<BookingStatus | ''>('')
  const [error, setError] = useState('')

  useEffect(() => {
    listAllBookings()
      .then(setBookings)
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load bookings.')))
  }, [])

  const shown = bookings?.filter((item) => !status || item.status === status) ?? []

  return (
    <div className="dashboard-panel">
      <div className="admin-toolbar">
        <select value={status} onChange={(event) => setStatus(event.target.value as BookingStatus | '')} aria-label="Filter by status">
          <option value="">All statuses</option>
          {(Object.keys(STATUS_NAMES) as BookingStatus[]).map((value) => (
            <option key={value} value={value}>
              {STATUS_NAMES[value]}
            </option>
          ))}
        </select>
        {bookings && <span className="admin-card-meta">{shown.length} of {bookings.length} guide bookings</span>}
      </div>
      {error && <p className="explore-error" role="alert">{error}</p>}
      {bookings && shown.length === 0 && (
        <div className="explore-empty">
          <strong>{bookings.length === 0 ? 'No guide bookings yet.' : 'No bookings with this status.'}</strong>
          <p>Travelers’ booking requests to guides, sherpas, porters and drivers appear here.</p>
        </div>
      )}
      {shown.length > 0 && (
        <div className="admin-table-wrap">
          <table className="admin-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Traveler</th>
                <th>Guide</th>
                <th>Dates</th>
                <th>Total</th>
                <th>Status</th>
                <th>Requested</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((booking) => (
                <tr key={booking.id}>
                  <td>{booking.id}</td>
                  <td>{booking.tourist_name}</td>
                  <td>
                    {booking.provider_name}
                    {booking.provider_category && <small className="admin-cell-note">{CATEGORY_LABELS[booking.provider_category]}</small>}
                  </td>
                  <td>
                    {formatDay(booking.start_date)} – {formatLastDay(booking.end_date)}
                  </td>
                  <td>{formatRate(booking.price_snapshot)}</td>
                  <td>
                    <span className={STATUS_PILL[booking.status]} title={BOOKING_STATUS_LABELS[booking.status]}>
                      {STATUS_NAMES[booking.status]}
                    </span>
                  </td>
                  <td>{booking.created_at ? formatDay(booking.created_at) : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
