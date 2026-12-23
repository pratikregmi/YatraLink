import { openInMapsUrl } from '../explore/map/geo'
import { destinationPhoto, photoByKey, placePhoto } from '../explore/photos'
import type { Stay } from './api'
import { formatAltitude, formatSourceDate, KIND_ICON } from './links'

type StayCardProps = {
  stay: Stay
  /** Show which destination the stay is in (on the all-stays page). */
  showDestination?: boolean
  onOpenDestination?: (slug: string) => void
  onRide?: (stay: Stay) => void
}

export function StayCard({ stay, showDestination = false, onOpenDestination, onRide }: StayCardProps) {
  const ownPhoto = stay.photo ? photoByKey(stay.photo) : undefined
  // Without a photo of the stay itself, show the place it is in, and say so.
  const photo = ownPhoto ?? (stay.place_slug ? placePhoto(stay.place_slug) : undefined) ?? destinationPhoto(stay.destination.slug)
  const recognition = stay.recognitions[0]

  return (
    <article className={`stay-card${recognition ? ' stay-card--recognised' : ''}`} id={`stay-${stay.slug}`}>
      <div className="stay-card-media">
        {photo ? <img src={photo.src} alt={ownPhoto ? stay.name : ''} loading="lazy" decoding="async" /> : <span aria-hidden="true">🛏️</span>}
        <span className="stay-card-kind">
          <span aria-hidden="true">{KIND_ICON[stay.kind]}</span> {stay.kind_label}
        </span>
        {photo && !ownPhoto && <span className="stay-card-photo-note">Photo of {photo.caption}, not the stay</span>}
      </div>

      <div className="stay-card-body">
        {recognition && (
          <span className="stay-card-award">
            <span aria-hidden="true">🏆</span> {recognition.title}
          </span>
        )}
        <span className="stay-card-where">
          {stay.area}
          {showDestination && (
            <>
              {' · '}
              {onOpenDestination ? (
                <button type="button" className="stay-card-destination" onClick={() => onOpenDestination(stay.destination.slug)}>
                  {stay.destination.name}
                </button>
              ) : (
                stay.destination.name
              )}
            </>
          )}
        </span>
        <h3>{stay.name}</h3>
        {(stay.altitude_m !== null || stay.former_name) && (
          <span className="stay-card-meta">
            {stay.altitude_m !== null && <span>⛰ {formatAltitude(stay.altitude_m)}</span>}
            {stay.former_name && <span>Formerly {stay.former_name}</span>}
          </span>
        )}
        <p>{stay.description}</p>

        {recognition && (
          <div className="stay-card-recognition">
            <p>{recognition.detail}</p>
            <span>
              Reported by{' '}
              {recognition.sources.map((source, index) => (
                <span key={source.url}>
                  {index > 0 && (index === recognition.sources.length - 1 ? ' and ' : ', ')}
                  <a href={source.url} target="_blank" rel="noopener noreferrer">
                    {source.label}
                  </a>
                  {source.date && ` (${formatSourceDate(source.date)})`}
                </span>
              ))}
            </span>
          </div>
        )}

        <div className="stay-card-actions">
          {stay.website ? (
            <a className="stay-card-book" href={stay.website} target="_blank" rel="noopener noreferrer">
              Visit website to book ↗
            </a>
          ) : (
            <span className="stay-card-no-site">No website found: ask locally or through a guide</span>
          )}
          <a className="tourist-link-button" href={openInMapsUrl(stay.maps_query)} target="_blank" rel="noopener noreferrer">
            📍 Map ↗
          </a>
          {onRide && (
            <button type="button" className="tourist-link-button ride-trigger" onClick={() => onRide(stay)}>
              🏍️ Get a ride
            </button>
          )}
        </div>

        <details className="stay-card-sources">
          <summary>Where this listing comes from</summary>
          <ul>
            {stay.sources.map((source) => (
              <li key={source.url}>
                <a href={source.url} target="_blank" rel="noopener noreferrer">
                  {source.label}
                </a>
                {source.date && ` · ${formatSourceDate(source.date)}`}
              </li>
            ))}
          </ul>
        </details>
      </div>
    </article>
  )
}
