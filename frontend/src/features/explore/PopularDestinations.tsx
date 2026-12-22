import { useEffect, useState } from 'react'

import { listDestinations, type DestinationSummary } from './api'
import { DestinationCard } from './ExplorePage'
import './explore.css'

type PopularDestinationsProps = {
  navigate: (path: string) => void
}

export function PopularDestinations({ navigate }: PopularDestinationsProps) {
  const [destinations, setDestinations] = useState<DestinationSummary[]>([])

  useEffect(() => {
    let active = true
    listDestinations()
      .then((data) => active && setDestinations(data.slice(0, 6)))
      .catch(() => undefined)
    return () => {
      active = false
    }
  }, [])

  if (destinations.length === 0) return null

  return (
    <section className="home-destinations" id="destinations">
      <div className="home-destinations-heading">
        <div>
          <span className="section-label">EXPLORE NEPAL</span>
          <h2>
            Start with a place,
            <br />
            <span>meet the people who know it.</span>
          </h2>
        </div>
        <button type="button" className="text-link home-destinations-all" onClick={() => navigate('/explore')}>
          See all destinations <span>→</span>
        </button>
      </div>
      <div className="destination-grid">
        {destinations.map((destination) => (
          <DestinationCard
            key={destination.slug}
            destination={destination}
            onOpen={() => {
              navigate(`/explore/${destination.slug}`)
              window.scrollTo({ top: 0 })
            }}
          />
        ))}
      </div>
    </section>
  )
}
