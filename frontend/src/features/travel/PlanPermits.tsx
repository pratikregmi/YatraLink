import { useEffect, useState } from 'react'

import { KIND_ICON, listPermitsFor, type Permit } from './api'
import './travel.css'

type PlanPermitsProps = {
  destinations: string[]
  navigate: (path: string) => void
}

/** The permits and entry fees the places in a trip plan need. */
export function PlanPermits({ destinations, navigate }: PlanPermitsProps) {
  const key = [...destinations].sort().join(',')
  const [loaded, setLoaded] = useState<{ key: string; permits: Permit[] } | null>(null)

  useEffect(() => {
    if (!key) return
    let active = true
    listPermitsFor(key.split(','))
      .then((permits) => active && setLoaded({ key, permits }))
      .catch(() => active && setLoaded({ key, permits: [] }))
    return () => {
      active = false
    }
  }, [key])

  if (!key || loaded?.key !== key) return null

  return (
    <section className="plan-permits" aria-labelledby="plan-permits-title">
      <h2 id="plan-permits-title">Permits and fees</h2>
      {loaded.permits.length === 0 ? (
        <p>We don’t know of a permit for the places in this plan.</p>
      ) : (
        <ul>
          {loaded.permits.map((permit) => (
            <li key={permit.slug}>
              <span aria-hidden="true">{KIND_ICON[permit.kind]}</span>
              <div>
                <strong>{permit.name}</strong>
                <small>
                  {permit.fees[0] ? `${permit.fees[0].who}: ${permit.fees[0].amount}` : 'Amount not confirmed'}
                  {' · '}
                  {permit.destinations.filter((place) => destinations.includes(place.slug)).map((place) => place.name).join(', ')}
                </small>
              </div>
            </li>
          ))}
        </ul>
      )}
      <button type="button" className="tourist-link-button" onClick={() => navigate('/permits')}>
        Details, sources and seasons →
      </button>
    </section>
  )
}
