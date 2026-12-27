import { useEffect, useState } from 'react'

import { getLocalSafety, type LocalSafety } from './api'
import './travel.css'

type PlanSafetyProps = { destinations: string[]; navigate: (path: string) => void }

/** Emergency numbers for a trip plan, plus an altitude warning when it goes high. */
export function PlanSafety({ destinations, navigate }: PlanSafetyProps) {
  const key = [...destinations].sort().join(',')
  const [loaded, setLoaded] = useState<{ key: string; places: LocalSafety[] } | null>(null)

  useEffect(() => {
    if (!key) return
    let active = true
    getLocalSafety(key.split(','))
      .then((places) => active && setLoaded({ key, places }))
      .catch(() => active && setLoaded({ key, places: [] }))
    return () => {
      active = false
    }
  }, [key])

  const high = loaded?.key === key ? loaded.places.filter((place) => place.high_altitude) : []

  return (
    <section className="plan-safety" aria-labelledby="plan-safety-title">
      <h2 id="plan-safety-title">Safety</h2>
      <p className="plan-safety-call">
        <a href="tel:1144"><strong>1144</strong> Tourist Police</a>
        <a href="tel:100"><strong>100</strong> Police</a>
        <a href="tel:102"><strong>102</strong> Ambulance</a>
      </p>
      {high.length > 0 && (
        <p className="plan-safety-altitude" role="note">
          🏔️ {high.map((place) => place.destination.name).join(', ')} {high.length === 1 ? 'goes' : 'go'} above 2,500 m. Plan extra nights to
          acclimatise and check your insurance covers helicopter rescue.
        </p>
      )}
      <button type="button" className="tourist-link-button" onClick={() => navigate('/safety')}>
        Safety and emergency info →
      </button>
    </section>
  )
}
