import { useEffect, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { listDestinations, type DestinationSummary } from './api'
import { destinationTone } from './labels'
import { destinationPhoto, type Photo } from './photos'
import { TouristShell } from './TouristShell'
import './explore-guide.css'

type ExplorePageProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

const INTERESTS = [
  { label: 'heritage', query: 'heritage' },
  { label: 'temples', query: 'temples' },
  { label: 'trekking', query: 'trekking' },
  { label: 'mountains', query: 'mountains' },
  { label: 'wildlife', query: 'wildlife' },
  { label: 'lakes', query: 'lakes' },
  { label: 'spiritual places', query: 'spiritual' },
]

const SUGGESTIONS = ['Patan Durbar Square', 'Boudhanath', 'Phewa Lake', 'Everest Base Camp', 'Lumbini']

/** The guidebook's chapters: an editorial grouping of destinations by the part of Nepal they're in. */
const CHAPTERS = [
  {
    key: 'valley',
    title: 'Kathmandu Valley and around',
    intro: 'Three old royal cities, temple squares and hill towns, all within a day’s reach of each other.',
    slugs: ['kathmandu', 'patan', 'bhaktapur', 'kirtipur', 'nagarkot', 'dhulikhel'],
  },
  {
    key: 'annapurna',
    title: 'Pokhara and the Annapurnas',
    intro: 'A lakeside city, old hill towns, and the trails that climb toward Manang and Mustang.',
    slugs: ['pokhara', 'bandipur', 'annapurna-region', 'manang', 'mustang'],
  },
  {
    key: 'himalaya',
    title: 'The high Himalaya',
    intro: 'Sherpa villages, monasteries and the trails toward Everest.',
    slugs: ['everest-region'],
  },
  {
    key: 'terai',
    title: 'The Terai lowlands',
    intro: 'Jungle, wildlife and the birthplace of the Buddha on Nepal’s southern plains.',
    slugs: ['chitwan', 'lumbini'],
  },
]

const POSTCARDS = ['patan', 'pokhara', 'everest-region']

function readQuery() {
  return new URLSearchParams(window.location.search).get('q') ?? ''
}

function stayLine(destination: DestinationSummary) {
  if (destination.stay_count === 0) return null
  const noun = destination.kind === 'Trekking region' ? 'lodges and stays' : destination.stay_count === 1 ? 'place to stay' : 'places to stay'
  return `${destination.stay_count} ${noun} listed`
}

function tagLine(tags: string[], count: number) {
  return tags.slice(0, count).map((tag) => `#${tag.toLowerCase()}`).join('  ')
}

function group(destinations: DestinationSummary[]) {
  const used = new Set<string>()
  const chapters = CHAPTERS.map((chapter) => {
    const items = chapter.slugs
      .map((slug) => destinations.find((destination) => destination.slug === slug))
      .filter((destination): destination is DestinationSummary => Boolean(destination))
    items.forEach((destination) => used.add(destination.slug))
    return { ...chapter, items }
  }).filter((chapter) => chapter.items.length > 0)
  const rest = destinations.filter((destination) => !used.has(destination.slug))
  if (rest.length > 0) chapters.push({ key: 'more', title: 'More of Nepal', intro: 'Other places worth the trip.', slugs: [], items: rest })
  return chapters
}

function PhotoCaption({ photo }: { photo: Photo }) {
  return (
    <figcaption className="gb-caption">
      {photo.caption} · <span>{photo.author}, {photo.license}</span>
    </figcaption>
  )
}

/** Kept for the home page's popular-destinations strip. */
export function DestinationCard({ destination, onOpen }: { destination: DestinationSummary; onOpen: () => void }) {
  const photo = destinationPhoto(destination.slug)
  return (
    <button type="button" className="destination-card" onClick={onOpen}>
      <span className={`destination-card-art ${destinationTone(destination.slug)}`} aria-hidden="true">
        {photo ? <img src={photo.src} alt="" loading="lazy" decoding="async" /> : <span>{destination.name.charAt(0)}</span>}
      </span>
      <span className="destination-card-body">
        <span className="destination-card-kind">
          {destination.kind} · {destination.region}
        </span>
        <strong>{destination.name}</strong>
        <span className="destination-card-tagline">{destination.tagline}</span>
        <span className="destination-card-tags">
          {destination.tags.slice(0, 3).map((tag) => (
            <span key={tag}>{tag}</span>
          ))}
        </span>
        {stayLine(destination) && <span className="destination-card-stays">🛏️ {stayLine(destination)}</span>}
      </span>
    </button>
  )
}

/** The first destination of a chapter, laid out like a two-page spread. */
function FeatureSpread({ destination, flip, onOpen }: { destination: DestinationSummary; flip: boolean; onOpen: () => void }) {
  const photo = destinationPhoto(destination.slug)
  return (
    <article className={`gb-spread${flip ? ' gb-spread--flip' : ''}`}>
      <figure className="gb-spread-photo">
        {photo ? (
          <img src={photo.src} alt={photo.caption} loading="lazy" decoding="async" />
        ) : (
          <span className={`gb-photo-fallback ${destinationTone(destination.slug)}`} />
        )}
        {photo && <PhotoCaption photo={photo} />}
      </figure>
      <div className="gb-spread-text">
        <span className="gb-label">
          {destination.kind} · {destination.region}
        </span>
        <h3>{destination.name}</h3>
        <p className="gb-spread-tagline">{destination.tagline}.</p>
        <p className="gb-tags">{tagLine(destination.tags, 4)}</p>
        {stayLine(destination) && <p className="gb-stays">{stayLine(destination)}</p>}
        <button type="button" className="gb-read" onClick={onOpen}>
          Read the guide to {destination.name} <span aria-hidden="true">→</span>
        </button>
      </div>
    </article>
  )
}

function Postcard({ destination, index, onOpen }: { destination: DestinationSummary; index: number; onOpen: () => void }) {
  const photo = destinationPhoto(destination.slug)
  return (
    <button type="button" className={`gb-postcard gb-postcard--tilt-${index % 3}`} onClick={onOpen}>
      <span className="gb-postcard-photo">
        {photo ? (
          <img src={photo.src} alt="" loading="lazy" decoding="async" />
        ) : (
          <span className={`gb-photo-fallback ${destinationTone(destination.slug)}`} />
        )}
        <span className="gb-stamp">{destination.kind}</span>
      </span>
      <span className="gb-postcard-text">
        <strong>{destination.name}</strong>
        <span>{destination.tagline}</span>
        <span className="gb-tags">{tagLine(destination.tags, 3)}</span>
      </span>
    </button>
  )
}

function IndexRow({ destination, number, onOpen }: { destination: DestinationSummary; number: number; onOpen: () => void }) {
  const photo = destinationPhoto(destination.slug)
  return (
    <li>
      <button type="button" className="gb-index-row" onClick={onOpen}>
        <span className="gb-index-no">{String(number).padStart(2, '0')}</span>
        <span className="gb-index-thumb" aria-hidden="true">
          {photo ? (
            <img src={photo.src} alt="" loading="lazy" decoding="async" />
          ) : (
            <span className={`gb-photo-fallback ${destinationTone(destination.slug)}`} />
          )}
        </span>
        <span className="gb-index-text">
          <strong>{destination.name}</strong>
          <span>
            {destination.kind} · {destination.region}
          </span>
          {destination.matched_places.length > 0 && (
            <span className="gb-index-match">Has: {destination.matched_places.map((place) => place.name).join(', ')}</span>
          )}
        </span>
        <span className="gb-index-go" aria-hidden="true">
          →
        </span>
      </button>
    </li>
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

  const jumpTo = (key: string) => {
    document.getElementById(`chapter-${key}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  const firstName = user?.full_name.split(' ')[0]
  const chapters = results && !query ? group(results) : []

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="explore" tone="paper">
      <div className="guidebook">
        <header className="gb-masthead">
          <div className="gb-masthead-text">
            <p className="gb-kicker">A field guide to Nepal, made with local people</p>
            <h1>
              {firstName ? (
                <>
                  Where to next, <em>{firstName}</em>?
                </>
              ) : (
                <>
                  Where in Nepal <em>shall we</em> go?
                </>
              )}
            </h1>
            <p className="gb-lede">Pick a place, read what it’s really like, then meet a local guide who knows it and speaks your language.</p>

            <form className="gb-search" onSubmit={handleSubmit} role="search">
              <label htmlFor="gb-search-input">I’d like to see</label>
              <span className="gb-search-field">
                <input
                  id="gb-search-input"
                  type="search"
                  value={draft}
                  onChange={(event) => setDraft(event.target.value)}
                  placeholder="Patan Durbar Square, Pokhara, a trek…"
                />
                {draft && (
                  <button type="button" className="gb-search-clear" onClick={() => runSearch('')} aria-label="Clear search">
                    ×
                  </button>
                )}
              </span>
              <button type="submit" className="gb-search-go">
                Find it <span aria-hidden="true">→</span>
              </button>
            </form>

            <p className="gb-moods" aria-label="Browse by interest">
              <span>or follow a mood:</span>
              {INTERESTS.map((interest) => {
                const active = query.toLowerCase() === interest.query
                return (
                  <button
                    type="button"
                    key={interest.query}
                    className={active ? 'gb-mood is-active' : 'gb-mood'}
                    aria-pressed={active}
                    onClick={() => runSearch(active ? '' : interest.query)}
                  >
                    {interest.label}
                  </button>
                )
              })}
            </p>
          </div>

          <div className="gb-postcard-stack" aria-hidden="true">
            {POSTCARDS.map((slug, index) => {
              const photo = destinationPhoto(slug)
              return photo ? (
                <span key={slug} className={`gb-stack-card gb-stack-card--${index}`}>
                  <img src={photo.src} alt="" decoding="async" />
                  <span>{photo.caption}</span>
                </span>
              ) : null
            })}
          </div>
        </header>

        {error && (
          <p className="explore-error" role="alert">
            {error}
          </p>
        )}
        {!results && !error && (
          <div className="gb-loading" aria-label="Loading destinations">
            <span />
            <span />
            <span />
          </div>
        )}

        {results && !query && (
          <>
            <nav className="gb-contents" aria-label="Chapters">
              <h2>Contents</h2>
              <ol>
                {chapters.map((chapter, index) => (
                  <li key={chapter.key}>
                    <button type="button" onClick={() => jumpTo(chapter.key)}>
                      <span className="gb-contents-no">{String(index + 1).padStart(2, '0')}</span>
                      <span className="gb-contents-title">{chapter.title}</span>
                      <span className="gb-contents-dots" aria-hidden="true" />
                      <span className="gb-contents-count">
                        {chapter.items.length} {chapter.items.length === 1 ? 'place' : 'places'}
                      </span>
                    </button>
                  </li>
                ))}
              </ol>
            </nav>

            {chapters.map((chapter, index) => {
              const [feature, ...rest] = chapter.items
              return (
                <section className="gb-chapter" id={`chapter-${chapter.key}`} key={chapter.key} aria-labelledby={`chapter-${chapter.key}-title`}>
                  <header className="gb-chapter-head">
                    <span className="gb-chapter-no" aria-hidden="true">
                      {String(index + 1).padStart(2, '0')}
                    </span>
                    <div>
                      <h2 id={`chapter-${chapter.key}-title`}>{chapter.title}</h2>
                      <p>{chapter.intro}</p>
                    </div>
                  </header>
                  <FeatureSpread destination={feature} flip={index % 2 === 1} onOpen={() => openDestination(feature)} />
                  {rest.length > 0 && (
                    <div className="gb-shelf">
                      {rest.map((destination, cardIndex) => (
                        <Postcard key={destination.slug} destination={destination} index={cardIndex + index} onOpen={() => openDestination(destination)} />
                      ))}
                    </div>
                  )}
                </section>
              )
            })}
          </>
        )}

        {results && query && (
          <section className="gb-results" aria-live="polite" aria-labelledby="gb-results-title">
            <header className="gb-results-head">
              <h2 id="gb-results-title">
                Index: <em>{query}</em>
              </h2>
              <span>
                {results.length} {results.length === 1 ? 'destination' : 'destinations'}
              </span>
              <button type="button" className="gb-link" onClick={() => runSearch('')}>
                Back to all chapters
              </button>
            </header>

            {results.length === 0 ? (
              <div className="gb-empty">
                <strong>Nothing in the guide matches “{query}” yet.</strong>
                <p>Try one of these instead:</p>
                <p className="gb-moods">
                  {SUGGESTIONS.map((suggestion) => (
                    <button type="button" key={suggestion} className="gb-mood" onClick={() => runSearch(suggestion)}>
                      {suggestion}
                    </button>
                  ))}
                </p>
              </div>
            ) : (
              <>
                <ol className="gb-index">
                  {results.map((destination, index) => (
                    <IndexRow key={destination.slug} destination={destination} number={index + 1} onOpen={() => openDestination(destination)} />
                  ))}
                </ol>
                {results.some((destination) => destination.stay_count > 0) && (
                  <p className="gb-stay-links">
                    <span>Where to stay:</span>
                    {results
                      .filter((destination) => destination.stay_count > 0)
                      .slice(0, 3)
                      .map((destination) => (
                        <button
                          type="button"
                          key={destination.slug}
                          className="gb-link"
                          onClick={() => {
                            navigate(`/stays?destination=${destination.slug}`)
                            window.scrollTo({ top: 0 })
                          }}
                        >
                          {destination.name} ({destination.stay_count})
                        </button>
                      ))}
                  </p>
                )}
              </>
            )}
          </section>
        )}
      </div>
    </TouristShell>
  )
}
