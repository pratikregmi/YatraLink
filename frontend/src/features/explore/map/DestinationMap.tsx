import type { DestinationDetail, MapLocation, Place } from '../api'
import { directionsUrl, distanceFrom, embedMapUrl, formatDistance, openInMapsUrl, zoomFor } from './geo'
import type { UserLocationState } from './useUserLocation'

type DestinationMapProps = {
  destination: DestinationDetail
  selected: Place | null
  onSelect: (place: Place | null) => void
  userLocation: UserLocationState
  onLocate: () => void
  onRide: (place: Place | null) => void
}

function precisionNote(location: MapLocation | null | undefined, isPlace: boolean) {
  if (!location) return 'This is spread across several villages, so there is no single pin. Open maps to search the area.'
  if (location.precision === 'point') return 'The pin marks the exact location.'
  return isPlace
    ? 'The pin marks a point inside this area, not an exact address.'
    : 'Showing the area. Pick a place below to see its exact pin.'
}

export function DestinationMap({ destination, selected, onSelect, userLocation, onLocate, onRide }: DestinationMapProps) {
  const target = selected ?? destination
  const targetLocation = selected ? (selected.location ?? null) : destination.location
  const fallback = destination.location
  const mapCenter = targetLocation ?? fallback
  const zoom = targetLocation
    ? selected
      ? zoomFor(targetLocation, selected.kind)
      : (destination.map_zoom ?? 13)
    : (destination.map_zoom ?? 12)
  const linkTarget = selected?.maps_query || destination.maps_query || `${target.name}, ${destination.name}`
  const distance = distanceFrom(userLocation, targetLocation)

  return (
    <section className="destination-map" id="map" aria-label={`Map of ${destination.name}`}>
      <div className="destination-map-frame">
        {mapCenter ? (
          <iframe
            key={`${target.name}-${zoom}`}
            title={`Map showing ${target.name}`}
            src={embedMapUrl(mapCenter, zoom, Boolean(targetLocation) && (Boolean(selected) || targetLocation?.precision === 'point'))}
            loading="lazy"
            referrerPolicy="no-referrer-when-downgrade"
          />
        ) : (
          <div className="destination-map-empty">Map not available for this destination.</div>
        )}
      </div>

      <div className="destination-map-panel">
        <span className="explore-eyebrow">On the map</span>
        <h2>{target.name}</h2>
        <p className="destination-map-note">{precisionNote(targetLocation, Boolean(selected))}</p>

        <div className="destination-map-distance" aria-live="polite">
          {distance !== null && (
            <p>
              <strong>About {formatDistance(distance)}</strong> from you in a straight line.
              <span> Roads and trails are longer. Use directions for travel time.</span>
            </p>
          )}
          {userLocation.status === 'ready' && distance === null && (
            <p>No single pin here, so we can’t measure the distance. Directions will search the area.</p>
          )}
          {userLocation.status === 'idle' && (
            <button type="button" className="map-locate-button" onClick={onLocate}>
              <span aria-hidden="true">◎</span> How far am I?
            </button>
          )}
          {userLocation.status === 'locating' && <p>Finding your location…</p>}
          {userLocation.status === 'denied' && (
            <p>Location access is off. Allow it in your browser settings to see distances.</p>
          )}
          {userLocation.status === 'unavailable' && (
            <p>
              {userLocation.message}{' '}
              <button type="button" className="tourist-link-button" onClick={onLocate}>Try again</button>
            </p>
          )}
        </div>

        <div className="destination-map-actions">
          <a className="tourist-primary" href={directionsUrl(linkTarget)} target="_blank" rel="noopener noreferrer">
            Get directions ↗
          </a>
          <a className="tourist-secondary" href={openInMapsUrl(linkTarget)} target="_blank" rel="noopener noreferrer">
            Open in Google Maps ↗
          </a>
          <button type="button" className="tourist-secondary ride-trigger" onClick={() => onRide(selected)}>
            <span aria-hidden="true">🏍️</span> Get a ride
          </button>
        </div>

        <div className="destination-map-places" role="list" aria-label={`Places in ${destination.name}`}>
          <button
            type="button"
            role="listitem"
            className={`map-place-chip${selected ? '' : ' map-place-chip--active'}`}
            onClick={() => onSelect(null)}
          >
            All of {destination.name}
          </button>
          {destination.places.map((place) => {
            const placeDistance = distanceFrom(userLocation, place.location)
            return (
              <button
                key={place.slug}
                type="button"
                role="listitem"
                className={`map-place-chip${selected?.slug === place.slug ? ' map-place-chip--active' : ''}`}
                onClick={() => onSelect(place)}
              >
                {place.name}
                {placeDistance !== null && <small>{formatDistance(placeDistance)}</small>}
              </button>
            )
          })}
        </div>
        <small className="destination-map-privacy">
          Your location is only used in this browser to measure distance. YatraLink doesn’t save it.
        </small>
      </div>
    </section>
  )
}
