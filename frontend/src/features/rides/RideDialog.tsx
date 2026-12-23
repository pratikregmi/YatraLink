import { useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'

import { getDestination, type DestinationDetail, type Place } from '../explore/api'
import { formatDistance, openInMapsUrl, type LatLng } from '../explore/map/geo'
import { useUserLocation } from '../explore/map/useUserLocation'
import { getRideOptions, type RideOptions } from './api'
import { estimateRide, formatRupees, isPhone, nearestStartingPoint, pathaoLink } from './estimate'
import './rides.css'

type RideDialogProps = {
  destinationSlug: string
  /** A place inside the destination; empty means the destination itself. */
  placeSlug?: string | null
  /** Pass it when the page already loaded the destination, to skip a request. */
  destination?: DestinationDetail | null
  /** The traveler's position, if the page already asked for it. */
  knownPosition?: LatLng | null
  /** A drop-off that is not a catalog place, such as a hotel. Listed first and chosen when given. */
  extraStop?: Place | null
  onClose: () => void
}

const MODE_ICON = { bike: '🏍️', car: '🚕' } as const
const ME = 'me'

export function RideDialog({ destinationSlug, placeSlug, destination: givenDestination, knownPosition, extraStop, onClose }: RideDialogProps) {
  const [options, setOptions] = useState<RideOptions | null>(null)
  const [fetchedDestination, setFetchedDestination] = useState<DestinationDetail | null>(null)
  const [error, setError] = useState('')
  const [targetSlug, setTargetSlug] = useState(extraStop?.slug ?? placeSlug ?? '')
  const [fromChoice, setFromChoice] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)
  const { state: locationState, request: requestLocation } = useUserLocation()
  const closeRef = useRef<HTMLButtonElement>(null)
  const onCloseRef = useRef(onClose)
  useEffect(() => {
    onCloseRef.current = onClose
  }, [onClose])

  const destination = givenDestination ?? fetchedDestination

  useEffect(() => {
    let active = true
    getRideOptions()
      .then((result) => active && setOptions(result))
      .catch(() => active && setError('Ride prices couldn’t load. Check your connection and try again.'))
    if (!givenDestination) {
      getDestination(destinationSlug)
        .then((result) => active && setFetchedDestination(result))
        .catch(() => active && setError('We couldn’t load this destination.'))
    }
    return () => {
      active = false
    }
  }, [destinationSlug, givenDestination])

  useEffect(() => {
    closeRef.current?.focus()
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onCloseRef.current()
    }
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    window.addEventListener('keydown', onKey)
    return () => {
      document.body.style.overflow = previousOverflow
      window.removeEventListener('keydown', onKey)
    }
  }, [])

  const stops = destination ? [...(extraStop ? [extraStop] : []), ...destination.places] : []
  const place = stops.find((item) => item.slug === targetSlug) ?? null
  const targetName = place ? place.name : destination?.name ?? ''
  const target = place?.location ?? destination?.location ?? null
  const measuredToCentre = Boolean(place && !place.location && destination?.location)
  const noRideNote = options?.no_ride_destinations[destinationSlug] ?? null

  const myPosition = knownPosition ?? (locationState.status === 'ready' ? locationState.position : null)
  const autoFrom = myPosition ? ME : options && target ? nearestStartingPoint(options.starting_points, target)?.slug ?? null : null
  const from = fromChoice ?? autoFrom
  const fromPoint = options?.starting_points.find((point) => point.slug === from) ?? null
  const origin = from === ME ? myPosition : fromPoint?.location ?? null
  const estimate = options && origin && target && !noRideNote ? estimateRide(options, origin, target) : null

  const dropOff = destination ? (place ? `${place.name}, ${destination.name}` : destination.name) : ''
  const dropOffQuery = place?.maps_query || destination?.maps_query || dropOff

  const chooseMe = () => {
    setFromChoice(ME)
    if (!knownPosition && locationState.status !== 'ready') requestLocation()
  }

  const copyDropOff = async () => {
    try {
      await navigator.clipboard.writeText(`${dropOff}, Nepal\n${openInMapsUrl(dropOffQuery)}`)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 2000)
    } catch {
      setCopied(false)
    }
  }

  // Rendered on <body> so no transformed page wrapper can clip the fixed backdrop.
  return createPortal(
    <div
      className="ride-backdrop"
      onClick={(event) => {
        if (event.target === event.currentTarget) onCloseRef.current()
      }}
    >
      <div className="ride-dialog" role="dialog" aria-modal="true" aria-labelledby="ride-dialog-title">
        <header className="ride-dialog-head">
          <div>
            <span className="ride-eyebrow">Get a ride</span>
            <h2 id="ride-dialog-title">{targetName ? `To ${targetName}` : 'Loading…'}</h2>
            {place && destination && <p>{destination.name}</p>}
          </div>
          <button ref={closeRef} type="button" className="ride-close" onClick={() => onCloseRef.current()} aria-label="Close">
            ×
          </button>
        </header>

        {error && <p className="ride-error" role="alert">{error}</p>}
        {!error && (!options || !destination) && <div className="ride-loading" aria-label="Loading ride options" />}

        {options && destination && (
          <div className="ride-body">
            <div className="ride-field">
              <span className="ride-label">Drop-off</span>
              <select value={targetSlug} onChange={(event) => setTargetSlug(event.target.value)} aria-label="Drop-off">
                <option value="">{destination.name} (centre)</option>
                {stops.map((item) => (
                  <option key={item.slug} value={item.slug}>{item.name}</option>
                ))}
              </select>
            </div>

            {noRideNote ? (
              <div className="ride-note ride-note--info">
                <strong>No city ride goes here</strong>
                <p>{noRideNote}</p>
              </div>
            ) : (
              <>
                <div className="ride-field">
                  <span className="ride-label">Pick-up</span>
                  <div className="ride-chips" role="radiogroup" aria-label="Pick-up">
                    <button type="button" role="radio" aria-checked={from === ME} className={`ride-chip${from === ME ? ' ride-chip--on' : ''}`} onClick={chooseMe}>
                      ◎ My location
                    </button>
                    {options.starting_points.map((point) => (
                      <button
                        key={point.slug}
                        type="button"
                        role="radio"
                        aria-checked={from === point.slug}
                        className={`ride-chip${from === point.slug ? ' ride-chip--on' : ''}`}
                        onClick={() => setFromChoice(point.slug)}
                      >
                        {point.name}
                      </button>
                    ))}
                  </div>
                  {from === ME && !myPosition && (
                    <p className="ride-hint" role="status">
                      {locationState.status === 'locating' && 'Finding your location…'}
                      {locationState.status === 'denied' && 'Location access is off. Allow it in your browser, or pick a starting point.'}
                      {locationState.status === 'unavailable' && locationState.message}
                      {locationState.status === 'idle' && 'Allow location access to measure from where you are.'}
                    </p>
                  )}
                </div>

                {!target && <p className="ride-hint">This drop-off has no single map pin, so we can’t measure the distance.</p>}

                {estimate && (
                  <>
                    <p className="ride-route">
                      <strong>≈ {formatDistance(estimate.roadKm)}</strong> by road
                      <span> · {formatDistance(estimate.straightKm)} in a straight line{measuredToCentre ? `, measured to the centre of ${destination.name}` : ''}</span>
                    </p>

                    {estimate.tooFar ? (
                      <div className="ride-note">
                        <strong>Too far for a city ride estimate</strong>
                        <p>
                          Long trips like this are usually made by bus, flight or a private car. Pathao’s app shows
                          whether a ride is offered and its price.
                        </p>
                      </div>
                    ) : (
                      <div className="ride-fares">
                        {estimate.fares.map(({ rate, amount }) => (
                          <article key={rate.mode} className="ride-fare">
                            <div className="ride-fare-top">
                              <span className="ride-fare-icon" aria-hidden="true">{MODE_ICON[rate.mode]}</span>
                              <div>
                                <h3>{rate.label}</h3>
                                <small>{rate.basis === 'average' ? `Average Rs ${rate.per_km}/km` : `Draft cap Rs ${rate.per_km}/km`}</small>
                              </div>
                            </div>
                            <p className="ride-fare-amount">
                              <span>{rate.basis === 'average' ? 'about' : 'up to'}</span> {formatRupees(amount)}
                            </p>
                            <a className="tourist-primary tourist-primary--block" href={pathaoLink(options.provider, rate.mode)} target="_blank" rel="noopener noreferrer">
                              {isPhone() ? `Open ${options.provider.name}` : `${options.provider.name} ${rate.mode === 'bike' ? 'Bike' : 'Car'}`} ↗
                            </a>
                          </article>
                        ))}
                      </div>
                    )}
                  </>
                )}

                <ol className="ride-steps">
                  <li>Open {options.provider.name}. It asks you to sign in, or goes straight to booking if you already are.</li>
                  <li>Choose Bike or Car and search for <strong>{dropOff}</strong> as your drop-off.</li>
                  <li>{options.provider.name} shows the exact fare before you confirm. Our numbers are estimates.</li>
                </ol>

                <div className="ride-actions">
                  <button type="button" className="tourist-secondary" onClick={copyDropOff}>
                    {copied ? '✓ Copied' : 'Copy drop-off'}
                  </button>
                  {!isPhone() && (
                    <a className="tourist-secondary" href={options.provider.website} target="_blank" rel="noopener noreferrer">
                      Get the {options.provider.name} app ↗
                    </a>
                  )}
                </div>

                <details className="ride-sources">
                  <summary>How we estimate</summary>
                  <p>
                    Distance is the straight line between the two pins times {options.road_factor}, because roads wind.
                    We only use published figures:
                  </p>
                  <ul>
                    {options.rates.map((rate) => (
                      <li key={rate.mode}>
                        <strong>{rate.label}:</strong> {rate.basis_note}{' '}
                        {rate.sources.map((source, index) => (
                          <span key={source.url}>
                            {index > 0 && ' · '}
                            <a href={source.url} target="_blank" rel="noopener noreferrer">{source.label}</a> ({source.published})
                          </span>
                        ))}
                      </li>
                    ))}
                  </ul>
                  <p>YatraLink isn’t part of {options.provider.name} and gets nothing from your booking. Your location stays in this browser.</p>
                </details>
              </>
            )}
          </div>
        )}
      </div>
    </div>,
    document.body,
  )
}
