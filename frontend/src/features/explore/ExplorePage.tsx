import { useEffect, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { listDestinations, type DestinationSummary } from './api'
import { destinationTone } from './labels'
import { PhotoCreditLine } from './PhotoCredit'
import { destinationPhoto } from './photos'
import { TouristShell } from './TouristShell'

type ExplorePageProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

const INTERESTS = [
  { label: 'Heritage', query: 'heritage' },
  { label: 'Temples', query: 'temples' },
  { label: 'Trekking', query: 'trekking' },
  { label: 'Mountains', query: 'mountains' },
  { label: 'Wildlife', query: 'wildlife' },
  { label: 'Lakes', query: 'lakes' },
  { label: 'Spiritual', query: 'spiritual' },
]

const SUGGESTIONS = ['Patan Durbar Square', 'Boudhanath', 'Phewa Lake', 'Everest Base Camp', 'Lumbini']

function readQuery() {
  return new URLSearchParams(window.location.search).get('q') ?? ''
}

export function DestinationCard({ destination, onOpen }: { destination: DestinationSummary; onOpen: () => void }) {
  const photo = destinationPhoto(destination.slug)
  return (
    <button type="button" className="destination-card" onClick={onOpen}>
      <span className={`destination-card-art ${destinationTone(destination.slug)}`} aria-hidden="true">
        {photo ? (
          <img src={photo.src} alt="" loading="lazy" decoding="async" />
        ) : (
          <span>{destination.name.charAt(0)}</span>
        )}
      </span>
      <span className="destination-card-body">
        <span className="destination-card-kind">
          {destination.kind} · {destination.region}
        </span>
        <strong>{destination.name}</strong>
        <span className="destination-card-tagline">{destination.tagline}</span>
        {destination.matched_places.length > 0 && (
          <span className="destination-card-matches">
            {destination.matched_places.map((place) => (
              <span key={place.slug}>📍 {place.name}</span>
            ))}
          </span>
        )}
        <span className="destination-card-tags">
          {destination.tags.slice(0, 3).map((tag) => (
            <span key={tag}>{tag}</span>
          ))}
        </span>
        {destination.stay_count > 0 && (
          <span className="destination-card-stays">
            🛏️ {destination.stay_count} {destination.kind === 'Trekking region' ? 'lodges and stays' : 'places to stay'} listed
          </span>
        )}
      </span>
    </button>
  )
}

export function ExplorePage({ navigate, onRequireLogin }: ExplorePageProps) {
  const { user } = useAuth()
  const [draft, setDraft] = useState(readQuery)
  const [query, setQuery] = useState(readQuery)
  const [results, setResults] = useState<DestinationSummary[] | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    listDestinations(query)
      .then((data) => {
        if (active) {
          setResults(data)
          setError('')
        }
      })
      .catch((loadError) => {
        if (active) setError(getApiErrorMessage(loadError, 'Could not load destinations.'))
      })
    return () => {
      active = false
    }
  }, [query])

  const runSearch = (value: string) => {
    setDraft(value)
    setQuery(value.trim())
    const url = value.trim() ? `/explore?q=${encodeURIComponent(value.trim())}` : '/explore'
    window.history.replaceState({}, '', url)
  }

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    runSearch(draft)
  }

  const openDestination = (destination: DestinationSummary) => {
    const place = destination.matched_places[0]
    navigate(`/explore/${destination.slug}${place ? `#${place.slug}` : ''}`)
    window.scrollTo({ top: 0 })
  }

  const firstName = user?.full_name.split(' ')[0]
  const heroPhoto = destinationPhoto('patan')

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="explore">
      <section className="explore-hero" style={heroPhoto ? { backgroundImage: `linear-gradient(115deg, rgba(4, 36, 63, 0.92) 0%, rgba(6, 60, 104, 0.78) 45%, rgba(8, 119, 199, 0.35) 100%), url(${heroPhoto.src})` } : undefined}>
        <span className="explore-eyebrow">Explore Nepal</span>
        <h1>{firstName ? `Where to next, ${firstName}?` : 'Where do you want to go in Nepal?'}</h1>
        <p>
          Search cities, heritage sites, treks and parks, then meet local guides who know the place and speak your language.
        </p>

        <form className="explore-search" onSubmit={handleSubmit} role="search">
          <span aria-hidden="true" className="explore-search-icon">⌕</span>
          <input
            type="search"
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="Try “Patan Durbar Square”, “Pokhara” or “trekking”"
            aria-label="Search destinations and places"
          />
          {draft && (
            <button type="button" className="explore-search-clear" onClick={() => runSearch('')} aria-label="Clear search">
              ×
            </button>
          )}
          <button type="submit" className="tourist-primary">Search</button>
        </form>

        <div className="explore-chips" aria-label="Browse by interest">
          {INTERESTS.map((interest) => (
            <button
              type="button"
              key={interest.query}
              className={`explore-chip${query.toLowerCase() === interest.query ? ' is-active' : ''}`}
              onClick={() => runSearch(query.toLowerCase() === interest.query ? '' : interest.query)}
            >
              {interest.label}
            </button>
          ))}
        </div>
        {heroPhoto && <PhotoCreditLine photo={heroPhoto} className="photo-credit--on-dark" />}
      </section>

      <section className="explore-results" aria-live="polite">
        <div className="explore-results-heading">
          <h2>{query ? `Results for “${query}”` : 'Popular destinations'}</h2>
          {results && <span>{results.length} destination{results.length === 1 ? '' : 's'}</span>}
        </div>

        {error && <p className="explore-error" role="alert">{error}</p>}
        {!results && !error && <div className="explore-skeleton-grid">{[0, 1, 2].map((key) => <span key={key} />)}</div>}

        {results && results.length === 0 && (
          <div className="explore-empty">
            <strong>No destinations match “{query}”.</strong>
            <p>Try one of these:</p>
            <div className="explore-chips">
              {SUGGESTIONS.map((suggestion) => (
                <button type="button" key={suggestion} className="explore-chip" onClick={() => runSearch(suggestion)}>
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        )}

        {query && results && results.some((destination) => destination.stay_count > 0) && (
          <div className="explore-stay-links" aria-label="Where to stay">
            <span>🛏️ Where to stay:</span>
            {results
              .filter((destination) => destination.stay_count > 0)
              .slice(0, 3)
              .map((destination) => (
                <button
                  type="button"
                  key={destination.slug}
                  className="explore-chip"
                  onClick={() => {
                    navigate(`/stays?destination=${destination.slug}`)
                    window.scrollTo({ top: 0 })
                  }}
                >
                  {destination.name} · {destination.stay_count}
                </button>
              ))}
          </div>
        )}

        {results && results.length > 0 && (
          <div className="destination-grid">
            {results.map((destination) => (
              <DestinationCard key={destination.slug} destination={destination} onOpen={() => openDestination(destination)} />
            ))}
          </div>
        )}
      </section>
    </TouristShell>
  )
}
