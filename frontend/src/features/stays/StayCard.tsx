import type { CSSProperties } from 'react'
import { openInMapsUrl } from '../explore/map/geo'
import { destinationPhoto, photoByKey, placePhoto } from '../explore/photos'
import type { Stay } from './api'
import { formatAltitude, KIND_ICON } from './links'
import { AddToTrip } from '../trips/AddToTrip'

export type StayCardActions = {
  /** Show which destination the stay is in (on the all-stays page). */
  showDestination?: boolean
  onOpenDestination?: (slug: string) => void
  onRide?: (stay: Stay) => void
}

type StayCardProps = StayCardActions & {
  stay: Stay
  open: boolean
  onToggle: () => void
  /** Unique per card on the page, so the open/close animation can follow it. */
  transitionName: string
}

export function StayCard({ stay, open, onToggle, transitionName, showDestination = false, onOpenDestination, onRide }: StayCardProps) {
  const ownPhoto = stay.photo ? photoByKey(stay.photo) : undefined
  // Without a photo of the stay itself, show the place it is in, and say so.
  const photo = ownPhoto ?? (stay.place_slug ? placePhoto(stay.place_slug) : undefined) ?? destinationPhoto(stay.destination.slug)
  const recognition = stay.recognitions[0]
  const classes = ['stay-card', recognition && 'stay-card--recognised', open && 'stay-card--open'].filter(Boolean).join(' ')
  const style = { viewTransitionName: transitionName } as CSSProperties
  const titleId = `${transitionName}-title`

  const where = (
    <span className="stay-card-where">
      📍 {stay.area}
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
  )

  return (
    <article className={classes} id={transitionName} style={style} aria-labelledby={titleId}>
      <div className="stay-card-media">
        {photo ? <img src={photo.src} alt={ownPhoto ? stay.name : ''} loading="lazy" decoding="async" /> : <span aria-hidden="true">🛏️</span>}
        <span className="stay-card-kind">
          <span aria-hidden="true">{KIND_ICON[stay.kind]}</span> {stay.kind_label}
        </span>
        {photo && !ownPhoto && <span className="stay-card-photo-note">Area photo: {photo.caption}</span>}
      </div>

      <div className="stay-card-body">
        {recognition && (
          <span className="stay-card-award">
            <span aria-hidden="true">🏆</span> {recognition.title}
          </span>
        )}
        {where}
        <h3 id={titleId}>
          {open ? (
            stay.name
          ) : (
            <button type="button" className="stay-card-toggle" aria-expanded="false" onClick={onToggle}>
              {stay.name}
            </button>
          )}
        </h3>
        {(stay.altitude_m !== null || (open && stay.former_name)) && (
          <span className="stay-card-meta">
            {stay.altitude_m !== null && <span>⛰ {formatAltitude(stay.altitude_m)}</span>}
            {open && stay.former_name && <span>Formerly {stay.former_name}</span>}
          </span>
        )}
        <p className="stay-card-description">{stay.description}</p>

        {open ? (
          <>
            {recognition && <p className="stay-card-recognition">{recognition.detail}</p>}
            <div className="stay-card-actions">
              {stay.website ? (
                <a className="stay-card-book" href={stay.website} target="_blank" rel="noopener noreferrer">
                  Reserve on the official site ↗
                </a>
              ) : (
                <span className="stay-card-no-site">Reserve locally or through your guide</span>
              )}
              <AddToTrip kind="stay" refId={stay.slug} name={stay.name} variant="small" />
              <a className="stay-card-action" href={openInMapsUrl(stay.maps_query)} target="_blank" rel="noopener noreferrer">
                📍 Map
              </a>
              {onRide && (
                <button type="button" className="stay-card-action ride-trigger" onClick={() => onRide(stay)}>
                  🏍️ Get a ride
                </button>
              )}
              {onOpenDestination && (
                <button type="button" className="stay-card-action" onClick={() => onOpenDestination(stay.destination.slug)}>
                  Explore {stay.destination.name} →
                </button>
              )}
            </div>
            <button type="button" className="stay-card-close" aria-expanded="true" aria-label={`Close ${stay.name}`} onClick={onToggle}>
              ✕
            </button>
          </>
        ) : (
          <span className="stay-card-more" aria-hidden="true">
            View details <span>↓</span>
          </span>
        )}
      </div>
    </article>
  )
}
