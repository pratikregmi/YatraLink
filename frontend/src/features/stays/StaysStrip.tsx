import { useEffect, useState } from 'react'

import { getStayGuide, type Stay } from './api'
import { StayCard } from './StayCard'
import '../food/food.css'
import './stays.css'

type StaysStripProps = {
  navigate: (path: string) => void
}

/** Home page teaser: the stays with a published 2026 recognition. Renders nothing until they load. */
export function StaysStrip({ navigate }: StaysStripProps) {
  const [stays, setStays] = useState<Stay[]>([])

  useEffect(() => {
    let active = true
    getStayGuide()
      .then((data) => active && setStays(data.stays.filter((stay) => stay.recognitions.length > 0).slice(0, 2)))
      .catch(() => undefined)
    return () => {
      active = false
    }
  }, [])

  if (stays.length === 0) return null

  const go = (path: string) => {
    navigate(path)
    window.scrollTo({ top: 0 })
  }

  return (
    <section className="stays-strip" id="stays">
      <div className="taste-strip-heading">
        <div>
          <span className="section-label">PLACES TO STAY</span>
          <h2>
            From city hotels to
            <br />
            <span>lodges on the Annapurna Circuit.</span>
          </h2>
        </div>
        <button type="button" className="text-link" onClick={() => go('/stays')}>
          Find a place to stay <span>→</span>
        </button>
      </div>
      <div className="stay-grid stay-grid--two">
        {stays.map((stay) => (
          <StayCard key={stay.slug} stay={stay} showDestination onOpenDestination={(slug) => go(`/explore/${slug}#stays`)} />
        ))}
      </div>
    </section>
  )
}
