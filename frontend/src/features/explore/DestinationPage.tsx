import { useEffect, useMemo, useState } from 'react'

import { getApiErrorMessage, getApiErrorStatus } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { getDestination, listGuides, listLanguages, type DestinationDetail, type Guide, type Place } from './api'
import { StoriesStrip } from '../blogs/StoriesStrip'
import { GuideCard } from './GuideCard'
import { formatRange, isCompleteRange, localToday, readTripDates, saveTripDates, type TripDates } from './tripDates'
import { CATEGORY_LABELS, destinationTone } from './labels'
import { DestinationMap } from './map/DestinationMap'
import { directionsUrl, distanceFrom, formatDistance } from './map/geo'
import './map/map.css'
import { useUserLocation } from './map/useUserLocation'
import { destinationPhoto, placePhoto } from './photos'
import { TouristShell } from './TouristShell'
import { RideDialog } from '../rides/RideDialog'
import { DishCard } from '../food/DishCard'
import { DestinationHighlights } from './DestinationHighlights'
import { DestinationStays } from '../stays/DestinationStays'
import { CultureStrip } from '../cultures/CultureStrip'
import { TrekRoutePanel } from '../stays/TrekRoutePanel'
import { AddToTrip } from '../trips/AddToTrip'
import { DestinationTravelInfo } from '../travel/DestinationTravelInfo'
import { DestinationSafety } from '../travel/DestinationSafety'

type DestinationPageProps = {
  slug: string
  navigate: (path: string) => void
  onRequireLogin: () => void
}

const LANGUAGE_STORAGE_KEY = 'yatra-preferred-language'

// Section anchors that are not place slugs.
const SECTION_HASHES = new Set(['stays', 'food', 'guides', 'map'])

function readHashPlace() {
  const hash = window.location.hash.replace(/^#/, '')
  return SECTION_HASHES.has(hash) ? '' : hash
}

export function DestinationPage({ slug, navigate, onRequireLogin }: DestinationPageProps) {
  const { user } = useAuth()
  const [destination, setDestination] = useState<DestinationDetail | null>(null)
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState('')
  const [languages, setLanguages] = useState<string[]>([])
  const [language, setLanguage] = useState(() => window.localStorage.getItem(LANGUAGE_STORAGE_KEY) ?? '')
  const [guides, setGuides] = useState<Guide[] | null>(null)
  const [guideError, setGuideError] = useState('')
  const [dates, setDates] = useState<TripDates>(readTripDates)
  const datesReady = isCompleteRange(dates)
  const queryFrom = datesReady ? dates.first : ''
  const queryTo = datesReady ? dates.last : ''
  const [focusPlace, setFocusPlace] = useState(readHashPlace)
  const [ridePlace, setRidePlace] = useState<string | null | undefined>(undefined)
  // A stay picked as the drop-off; cleared whenever the dialog closes.
  const [rideStop, setRideStop] = useState<Place | null>(null)
  const [mapPlaceSlug, setMapPlaceSlug] = useState<string | null>(() => readHashPlace() || null)
  const { state: userLocation, request: requestUserLocation } = useUserLocation()

  useEffect(() => {
    let active = true
    getDestination(slug)
      .then((data) => {
        if (!active) return
        setDestination(data)
        document.title = `${data.name} · Explore Nepal · YatraOne`
      })
      .catch((loadError) => {
        if (!active) return
        if (getApiErrorStatus(loadError) === 404) setNotFound(true)
        else setError(getApiErrorMessage(loadError, 'Could not load this destination.'))
      })
    listLanguages()
      .then((data) => active && setLanguages(data))
      .catch(() => undefined)
    return () => {
      active = false
    }
  }, [slug])

  // Guides are a signed-in feature: travelers log in to see and contact local people.
  useEffect(() => {
    if (!user) return
    let active = true
    listGuides({ destination: slug, language: language || undefined, availableFrom: queryFrom || undefined, availableTo: queryTo || undefined })
      .then((data) => {
        if (active) {
          setGuides(data)
          setGuideError('')
        }
      })
      .catch((loadError) => active && setGuideError(getApiErrorMessage(loadError, 'Could not load guides.')))
    return () => {
      active = false
    }
  }, [slug, language, user, queryFrom, queryTo])

  useEffect(() => {
    if (!destination || !focusPlace) return
    const element = document.getElementById(`place-${focusPlace}`)
    element?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }, [destination, focusPlace])

  const chooseLanguage = (value: string) => {
    setLanguage(value)
    setGuides(null)
    if (value) window.localStorage.setItem(LANGUAGE_STORAGE_KEY, value)
    else window.localStorage.removeItem(LANGUAGE_STORAGE_KEY)
  }

  const chooseDates = (next: TripDates) => {
    // Moving the first day past the last day drags the last day along.
    const fixed = next.first && next.last && next.last < next.first ? { ...next, last: next.first } : next
    const wasReady = isCompleteRange(dates)
    setDates(fixed)
    saveTripDates(fixed)
    if (isCompleteRange(fixed) || wasReady) setGuides(null)
  }

  const guideLink = (id: number) => {
    const params = new URLSearchParams({ from: slug })
    if (datesReady) {
      params.set('first', dates.first)
      params.set('last', dates.last)
    }
    return `/guides/${id}?${params.toString()}`
  }

  const heroPhoto = destinationPhoto(slug)

  const focusedPlace = useMemo(
    () => destination?.places.find((place) => place.slug === focusPlace),
    [destination, focusPlace],
  )

  const mapPlace = useMemo(
    () => destination?.places.find((place) => place.slug === mapPlaceSlug) ?? null,
    [destination, mapPlaceSlug],
  )

  const showOnMap = (place: Place | null, scroll = false) => {
    setMapPlaceSlug(place?.slug ?? null)
    if (scroll) document.getElementById('map')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  if (notFound) {
    return (
      <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="explore">
        <div className="explore-empty explore-empty--page">
          <strong>We couldn’t find that destination.</strong>
          <button type="button" className="tourist-primary" onClick={() => navigate('/explore')}>Browse all destinations</button>
        </div>
      </TouristShell>
    )
  }

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="explore">
      <nav className="explore-breadcrumb" aria-label="Breadcrumb">
        <button type="button" onClick={() => navigate('/explore')}>Explore Nepal</button>
        <span aria-hidden="true">/</span>
        <span>{destination?.name ?? (error || notFound ? 'Not available' : '…')}</span>
      </nav>

      {error && <p className="explore-error" role="alert">{error}</p>}
      {!destination && !error && <div className="destination-hero destination-hero--loading" />}

      {destination && (
        <>
          <section
            className={`destination-hero ${destinationTone(destination.slug)}${heroPhoto ? ' destination-hero--photo' : ''}`}
            style={heroPhoto ? { backgroundImage: `linear-gradient(180deg, rgba(4, 24, 40, 0.15) 0%, rgba(4, 24, 40, 0.35) 45%, rgba(4, 24, 40, 0.85) 100%), url(${heroPhoto.src})` } : undefined}
          >
            <div>
              <span className="explore-eyebrow">{destination.kind} · {destination.region}</span>
              <h1>{destination.name}</h1>
              <p>{destination.tagline}</p>
              <div className="destination-hero-tags">
                {destination.tags.map((tag) => <span key={tag}>{tag}</span>)}
              </div>
            </div>
            <div className="destination-hero-actions">
              <a className="tourist-primary tourist-primary--light" href="#guides">
                Find a local guide ↓
              </a>
              <a className="destination-hero-secondary" href="#stays">
                🛏️ {destination.kind === 'Trekking region' ? 'Lodges' : 'Where to stay'}
                {destination.stay_count > 0 ? ` · ${destination.stay_count} listed` : ''} ↓
              </a>
              <a
                className="destination-hero-secondary"
                href={`/rentals?destination=${destination.slug}`}
                onClick={(event) => {
                  event.preventDefault()
                  navigate(`/rentals?destination=${destination.slug}`)
                }}
              >
                🛵 Rent a bike or car
              </a>
              <AddToTrip kind="destination" refId={destination.slug} name={destination.name} variant="light" />
            </div>
          </section>

          <DestinationMap
            destination={destination}
            selected={mapPlace}
            onSelect={(place) => showOnMap(place)}
            userLocation={userLocation}
            onLocate={requestUserLocation}
            onRide={(place) => setRidePlace(place?.slug ?? null)}
          />

          <section className="destination-layout">
            <div className="destination-main">
              <p className="destination-summary">{destination.summary}</p>

              <DestinationTravelInfo destinationSlug={destination.slug} destinationName={destination.name} navigate={navigate} />
              <DestinationSafety destinationSlug={destination.slug} destinationName={destination.name} navigate={navigate} />

              <h2 className="destination-section-title">Places to visit</h2>
              <div className="place-list">
                {destination.places.map((place) => (
                  <article
                    key={place.slug}
                    id={`place-${place.slug}`}
                    className={`place-card${place.slug === focusPlace ? ' place-card--focus' : ''}${placePhoto(place.slug) ? ' place-card--photo' : ''}`}
                  >
                    {placePhoto(place.slug) && (
                      <img className="place-card-photo" src={placePhoto(place.slug)!.src} alt={placePhoto(place.slug)!.caption} loading="lazy" decoding="async" />
                    )}
                    <span className="place-kind">{place.kind}</span>
                    <h3>{place.name}</h3>
                    <p>{place.description}</p>
                    <div className="place-card-map-row">
                      <button type="button" className="tourist-link-button" onClick={() => showOnMap(place, true)}>
                        📍 Show on map
                      </button>
                      <a
                        className="tourist-link-button"
                        href={directionsUrl(place.maps_query || `${place.name}, ${destination.name}`)}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        Directions ↗
                      </a>
                      <button type="button" className="tourist-link-button ride-trigger" onClick={() => setRidePlace(place.slug)}>
                        🏍️ Get a ride
                      </button>
                      {distanceFrom(userLocation, place.location) !== null && (
                        <span className="place-distance">
                          ≈ {formatDistance(distanceFrom(userLocation, place.location)!)} away
                        </span>
                      )}
                    </div>
                    <button
                      type="button"
                      className="tourist-link-button"
                      onClick={() => {
                        setFocusPlace(place.slug)
                        window.history.replaceState({}, '', `#${place.slug}`)
                        document.getElementById('guides')?.scrollIntoView({ behavior: 'smooth' })
                      }}
                    >
                      Guides for {place.name} →
                    </button>
                  </article>
                ))}
              </div>

              {destination.routes.map((route) => (
                <TrekRoutePanel
                  key={route.slug}
                  route={route}
                  destinationSlug={destination.slug}
                  places={destination.places}
                  onShowPlace={(place) => showOnMap(place, true)}
                  onOpenDestination={(slug, placeSlug) => {
                    navigate(`/explore/${slug}${placeSlug ? `#${placeSlug}` : ''}`)
                    window.scrollTo({ top: 0 })
                  }}
                />
              ))}

              <DestinationStays
                destinationSlug={destination.slug}
                destinationName={destination.name}
                trekking={destination.kind === 'Trekking region'}
                places={destination.places}
                navigate={navigate}
                onShowPlace={(place) => showOnMap(place, true)}
                onRide={
                  destination.kind === 'Trekking region'
                    ? undefined
                    : (stay) => {
                        setRideStop({
                          slug: `stay-${stay.slug}`,
                          name: stay.name,
                          kind: stay.kind_label,
                          description: stay.area,
                          location: stay.location,
                          maps_query: stay.maps_query,
                        })
                        setRidePlace(`stay-${stay.slug}`)
                      }
                }
              />

              {destination.highlights.length > 0 && (
                <>
                  <h2 className="destination-section-title">Things to see and do</h2>
                  <DestinationHighlights
                    highlights={destination.highlights}
                    places={destination.places}
                    onShowPlace={(place) => showOnMap(place, true)}
                  />
                </>
              )}

              {destination.dishes.length > 0 && (
                <section id="food" aria-labelledby="destination-food-title">
                  <h2 className="destination-section-title" id="destination-food-title">Local food to try</h2>
                  <div className="destination-food-grid">
                    {destination.dishes.slice(0, 4).map((dish) => (
                      <DishCard key={dish.slug} dish={dish} navigate={navigate} compact />
                    ))}
                  </div>
                  <button
                    type="button"
                    className="tourist-link-button destination-food-more"
                    onClick={() => {
                      navigate(`/food?destination=${destination.slug}`)
                      window.scrollTo({ top: 0 })
                    }}
                  >
                    {destination.dishes.length > 4 ? `All ${destination.dishes.length} dishes from ${destination.name}` : 'More about Nepali food'} →
                  </button>
                </section>
              )}

              <CultureStrip destinationSlug={destination.slug} destinationName={destination.name} navigate={navigate} />
            </div>

            <aside className="destination-facts">
              <div>
                <span>Best time to visit</span>
                <p>{destination.best_time}</p>
                <a className="tourist-link-button" href="#travel-info">Seasons, permits and fees ↑</a>
              </div>
              <div>
                <span>Getting there</span>
                <p>{destination.getting_there}</p>
              </div>
              <div>
                <span>Helpful local services</span>
                <p>{destination.suggested_services.map((service) => CATEGORY_LABELS[service]).join(' · ')}</p>
              </div>
              <small>General guidance only. Check current conditions, permits and entry fees before you travel.</small>
            </aside>
          </section>

          <StoriesStrip
            navigate={navigate}
            destination={destination.slug}
            title={`Stories from ${destination.name}`}
            subtitle="Place guides and traveler stories, with photos."
          />

          <section className="guides-section" id="guides">
            <div className="guides-heading">
              <div>
                <span className="explore-eyebrow">Local people</span>
                <h2>
                  Guides for {focusedPlace ? focusedPlace.name : destination.name}
                </h2>
                <p>
                  {datesReady
                    ? `Approved guides who cover ${destination.name} and are free every day from ${formatRange(dates.first, dates.last)}.`
                    : `Approved guides who cover ${destination.name}. Add your dates to see who’s free, and pick the language you’re most comfortable in.`}
                </p>
              </div>
              {user && (
                <div className="guide-filters">
                  <fieldset className="date-filter">
                    <legend>My dates</legend>
                    <label>
                      <span className="auth-visually-hidden">First day</span>
                      <input
                        type="date"
                        aria-label="First day"
                        min={localToday()}
                        value={dates.first}
                        onChange={(event) => chooseDates({ first: event.target.value, last: dates.last || event.target.value })}
                      />
                    </label>
                    <span aria-hidden="true">to</span>
                    <label>
                      <span className="auth-visually-hidden">Last day</span>
                      <input
                        type="date"
                        aria-label="Last day"
                        min={dates.first || localToday()}
                        value={dates.last}
                        onChange={(event) => chooseDates({ first: dates.first || event.target.value, last: event.target.value })}
                      />
                    </label>
                    {(dates.first || dates.last) && (
                      <button type="button" className="date-filter-clear" aria-label="Clear dates" onClick={() => chooseDates({ first: '', last: '' })}>
                        ×
                      </button>
                    )}
                  </fieldset>
                  <label className="language-filter">
                    <span>I speak</span>
                    <select value={language} onChange={(event) => chooseLanguage(event.target.value)}>
                      <option value="">Any language</option>
                      {languages.map((item) => (
                        <option key={item} value={item}>{item}</option>
                      ))}
                    </select>
                  </label>
                </div>
              )}
            </div>

            {!user && (
              <div className="guides-locked">
                <span aria-hidden="true">🔒</span>
                <div>
                  <strong>Log in to see local guides in {destination.name}</strong>
                  <p>Create a free traveler account to view guide profiles, languages and reviews, and to request a booking.</p>
                </div>
                <button type="button" className="tourist-primary" onClick={onRequireLogin}>Log in or sign up</button>
              </div>
            )}

            {user && guideError && <p className="explore-error" role="alert">{guideError}</p>}
            {user && !guides && !guideError && <div className="explore-skeleton-grid">{[0, 1].map((key) => <span key={key} />)}</div>}

            {user && guides && guides.length === 0 && (
              <div className="explore-empty">
                <strong>
                  {datesReady
                    ? `No guides ${language ? `who speak ${language} ` : ''}covering ${destination.name} are free every day from ${formatRange(dates.first, dates.last)}.`
                    : `No approved guides ${language ? `who speak ${language} ` : ''}cover ${destination.name} yet.`}
                </strong>
                <p>
                  {datesReady
                    ? 'Try other dates, or clear the dates to see every guide and message one about your trip.'
                    : `YatraOne is new and guides are joining. ${language ? 'Try “Any language”, or check back soon.' : 'Check back soon.'}`}
                </p>
                <div className="explore-empty-actions">
                  {datesReady && (
                    <button type="button" className="explore-chip" onClick={() => chooseDates({ first: '', last: '' })}>Clear dates</button>
                  )}
                  {language && (
                    <button type="button" className="explore-chip" onClick={() => chooseLanguage('')}>Show all languages</button>
                  )}
                </div>
              </div>
            )}

            {user && guides && guides.length > 0 && (
              <div className="guide-grid">
                {guides.map((guide) => (
                  <GuideCard
                    key={guide.id}
                    guide={guide}
                    highlightLanguage={language}
                    onOpen={() => {
                      navigate(guideLink(guide.id))
                      window.scrollTo({ top: 0 })
                    }}
                  />
                ))}
              </div>
            )}
          </section>
        </>
      )}
      {destination && ridePlace !== undefined && (
        <RideDialog
          destinationSlug={destination.slug}
          placeSlug={ridePlace}
          destination={destination}
          knownPosition={userLocation.status === 'ready' ? userLocation.position : null}
          extraStop={rideStop}
          onClose={() => {
            setRidePlace(undefined)
            setRideStop(null)
          }}
        />
      )}
    </TouristShell>
  )
}
