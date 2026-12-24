import { useOnline } from '../../lib/offline'
import './offline.css'

/** Shown while the device has no connection. */
export function OfflineBanner() {
  const online = useOnline()
  if (online) return null
  return (
    <div className="offline-banner" role="status">
      <span aria-hidden="true">📴</span>
      <p>
        <strong>You’re offline.</strong> Pages you’ve opened before still work, and trip plans you’ve opened are saved on this
        device. Booking, saving and messages need a connection.
      </p>
    </div>
  )
}
