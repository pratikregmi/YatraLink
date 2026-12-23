import { useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import type { Place } from '../explore/api'
import { getStayGuide, type Stay, type StayGuide } from './api'
import { compareLinks, compareTownFor } from './links'
import { StayCard } from './StayCard'
import './stays.css'

const SHOWN = 6

type DestinationStaysProps = {
  destinationSlug: string
  destinationName: string
  trekking: boolean
  places: Place[]
  navigate: (path: string) => void
  onShowPlace: (place: Place) => void
  onRide?: (stay: Stay) => void
}

/** "Where to stay" on a destination page: the areas to look in, then named stays. */
export function DestinationStays({ destinationSlug, destinationName, trekking, places, navigate, onShowPlace, onRide }: DestinationStaysProps) {
  const [guide, setGuide] = useState<StayGuide | null>(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let active = true
    getStayGuide({ destination: destinationSlug })
      .then((data) => {
        if (!active) return
        setGuide(data)
        setError('')
        // Arriving from "Where to stay" links elsewhere: bring the section into view once it has content.
        if (window.location.hash === '#stays') {
          window.setTimeout(() => document.getElementById('stays')?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 120)
        }
      })
      .catch((loadError) => active && setError(getApiErrorMessage(loadError, 'Places to stay couldn’t load.')))
    return () => {
      active = false
    }
  }, [destinationSlug, attempt])

  const openAll = () => {
    navigate(`/stays?destination=${destinationSlug}`)
    window.scrollTo({ top: 0 })
  }

  return (
    <section id="stays" className="destination-stays" aria-labelledby="destination-stays-title">
      <div className="destination-stays-heading">
        <h2 className="destination-section-title" id="destination-stays-title">
          {trekking ? `Lodges and where to sleep in ${destinationName}` : `Where to stay in ${destinationName}`}
        </h2>
        {guide && guide.stays.length > 0 && (
          <button type="button" className="tourist-link-button" onClick={openAll}>
            All stays in {destinationName} →
          </button>
        )}
      </div>

      {error && (
        <div className="explore-error stays-error" role="alert">
          {error}{' '}
          <button type="button" className="tourist-link-button" onClick={() => setAttempt((value) => value + 1)}>
            Try again
          </button>
        </div>
      )}
      {!guide && !error && <div className="stay-grid" aria-label="Loading">{[0, 1, 2].map((key) => <div key={key} className="stay-card stay-card--skeleton" />)}</div>}

      {guide && (
        <>
          {guide.areas.length > 0 && (
            <div className="stay-areas">
              {guide.areas.map((area) => {
                const place = places.find((candidate) => candidate.slug === area.place_slug)
                return (
                  <article key={area.name} className={`stay-area${area.trek_stop ? ' stay-area--trek' : ''}`}>
                    <span className="stay-area-kind">{area.trek_stop ? '🏔️ Lodge stop' : '🏘️ Area'}</span>
                    <h3>{area.name}</h3>
                    <p>{area.description}</p>
                    <span className="stay-area-good">Good for: {area.good_for}</span>
                    <div className="stay-area-actions">
                      {place && (
                        <button type="button" className="tourist-link-button" onClick={() => onShowPlace(place)}>
                          📍 On the map
                        </button>
                      )}
                    </div>
                  </article>
                )
              })}
            </div>
          )}

          {guide.stays.length > 0 && (
            <div className="stay-grid">
              {guide.stays.slice(0, SHOWN).map((stay) => (
                <StayCard key={stay.slug} stay={stay} onRide={onRide} />
              ))}
            </div>
          )}
          {guide.stays.length > SHOWN && (
            <button type="button" className="tourist-link-button destination-food-more" onClick={openAll}>
              See all {guide.stays.length} stays in {destinationName} →
            </button>
          )}

          <div className="stay-compare">
            <span>Compare more places, prices and dates in {compareTownFor(destinationSlug, destinationName)}:</span>
            {compareLinks(compareTownFor(destinationSlug, destinationName)).map((link) => (
              <a key={link.label} href={link.url} target="_blank" rel="noopener noreferrer">
                {link.label} ↗
              </a>
            ))}
          </div>
          <p className="stay-notice">{guide.notice}</p>
        </>
      )}
    </section>
  )
}
