import { useEffect, useMemo, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { PhotoCreditLine } from '../explore/PhotoCredit'
import { destinationPhoto, photoByKey } from '../explore/photos'
import { TouristShell } from '../explore/TouristShell'
import { getStayGuide, type StayGuide } from './api'
import { compareLinks, compareTownFor } from './links'
import { StayCard } from './StayCard'
import '../food/food.css'
import './stays.css'

type StaysPageProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

type Filters = { q: string; destination: string; kind: string }

const SUGGESTIONS = ['Pokhara', 'Thamel', 'Chitwan', 'Namche', 'Tilicho', 'Jomsom']

function readFilters(): Filters {
  const params = new URLSearchParams(window.location.search)
  return { q: params.get('q') ?? '', destination: params.get('destination') ?? '', kind: params.get('kind') ?? '' }
}

export function StaysPage({ navigate, onRequireLogin }: StaysPageProps) {
  const [filters, setFilters] = useState<Filters>(readFilters)
  const [draft, setDraft] = useState(() => readFilters().q)
  const [guide, setGuide] = useState<StayGuide | null>(null)
  const [error, setError] = useState('')
  // Which request the shown results belong to; while they differ, a new one is loading.
  const [loadedFor, setLoadedFor] = useState('')
  const [attempt, setAttempt] = useState(0)

  const requestKey = `${filters.q}|${filters.destination}|${filters.kind}|${attempt}`
  const loading = loadedFor !== requestKey

  useEffect(() => {
    let active = true
    getStayGuide(filters)
      .then((data) => {
        if (!active) return
        setGuide(data)
        setError('')
      })
      .catch((loadError) => active && setError(getApiErrorMessage(loadError, 'Places to stay couldn’t load.')))
      .finally(() => active && setLoadedFor(`${filters.q}|${filters.destination}|${filters.kind}|${attempt}`))
    return () => {
      active = false
    }
  }, [filters, attempt])

  // Keep filters in the address so a search can be shared or bookmarked.
  useEffect(() => {
    const params = new URLSearchParams()
    if (filters.q) params.set('q', filters.q)
    if (filters.destination) params.set('destination', filters.destination)
    if (filters.kind) params.set('kind', filters.kind)
    const query = params.toString()
    window.history.replaceState({}, '', `/stays${query ? `?${query}` : ''}`)
  }, [filters])

  const submit = (event: FormEvent) => {
    event.preventDefault()
    setFilters((current) => ({ ...current, q: draft.trim() }))
  }

  const search = (value: string) => {
    setDraft(value)
    setFilters((current) => ({ ...current, q: value }))
  }

  const openDestination = (slug: string) => {
    navigate(`/explore/${slug}#stays`)
    window.scrollTo({ top: 0 })
  }

  const destination = guide?.destinations.find((item) => item.slug === filters.destination)
  const heroPhoto = (filters.destination ? destinationPhoto(filters.destination) : undefined) ?? photoByKey('tilicho-lake')
  const filtered = Boolean(filters.q || filters.destination || filters.kind)
  const recognised = useMemo(() => (guide?.stays ?? []).filter((stay) => stay.recognitions.length > 0), [guide])
  const areaGroups = useMemo(() => {
    const groups = new Map<string, { name: string; slug: string; areas: StayGuide['areas'] }>()
    for (const area of guide?.areas ?? []) {
      const group = groups.get(area.destination.slug) ?? { name: area.destination.name, slug: area.destination.slug, areas: [] }
      group.areas.push(area)
      groups.set(area.destination.slug, group)
    }
    return [...groups.values()]
  }, [guide])

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="stays">
      <section
        className="stays-hero"
        style={heroPhoto ? { backgroundImage: `linear-gradient(90deg, rgba(3, 18, 32, 0.86) 0%, rgba(3, 18, 32, 0.55) 48%, rgba(3, 18, 32, 0.1) 100%), linear-gradient(0deg, rgba(3, 18, 32, 0.55) 0%, rgba(3, 18, 32, 0) 45%), url(${heroPhoto.src})` } : undefined}
      >
        <div className="stays-hero-copy">
          <span className="stays-eyebrow">{destination ? `Places to stay · ${destination.kind}` : 'Places to stay'}</span>
          <h1>{destination ? `Where to stay in ${destination.name}` : 'Where to stay in Nepal'}</h1>
          <p>
            {destination
              ? `${destination.count} ${destination.count === 1 ? 'stay' : 'stays'} and the best areas to look in, each linked to its own website so you can book direct.`
              : 'Hotels, heritage inns, jungle lodges and mountain lodges across the country, each linked to its own website so you can book direct.'}
          </p>
          {!filtered && guide && (
            <dl className="stays-hero-stats">
              <div>
                <dt>Stays</dt>
                <dd>{guide.destinations.reduce((sum, item) => sum + item.count, 0)}</dd>
              </div>
              <div>
                <dt>Destinations with stays</dt>
                <dd>{guide.destinations.filter((item) => item.count > 0).length}</dd>
              </div>
              {recognised.length > 0 && (
                <div>
                  <dt>On 2026 world lists</dt>
                  <dd>{recognised.length}</dd>
                </div>
              )}
            </dl>
          )}
        </div>
        {heroPhoto && <PhotoCreditLine photo={heroPhoto} className="photo-credit--on-dark stays-hero-credit" />}
      </section>

      <div className="stays-finder">
        <form className="stays-finder-bar" onSubmit={submit} role="search">
          <label className="stays-finder-field stays-finder-field--where">
            <span>Destination</span>
            <select
              value={filters.destination}
              onChange={(event) => setFilters((current) => ({ ...current, destination: event.target.value }))}
            >
              <option value="">Anywhere in Nepal</option>
              {guide?.destinations.map((item) => (
                <option key={item.slug} value={item.slug}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>
          <label className="stays-finder-field stays-finder-field--search">
            <span>Town, trek or hotel</span>
            <input
              type="search"
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              placeholder="Lakeside, Namche, Tilicho…"
              aria-label="Search places to stay"
            />
          </label>
          {draft && (
            <button type="button" className="stays-finder-clear" onClick={() => search('')} aria-label="Clear search">
              ×
            </button>
          )}
          <button type="submit" className="stays-finder-submit">Search</button>
        </form>

        <div className="stays-finder-foot">
          <div className="stays-kinds" role="tablist" aria-label="Kind of stay">
            <button
              type="button"
              role="tab"
              aria-selected={!filters.kind}
              className={`stays-kind${!filters.kind ? ' stays-kind--on' : ''}`}
              onClick={() => setFilters((current) => ({ ...current, kind: '' }))}
            >
              All
            </button>
            {guide?.kinds
              .filter((kind) => kind.count > 0 || filters.kind === kind.key)
              .map((kind) => (
                <button
                  key={kind.key}
                  type="button"
                  role="tab"
                  aria-selected={filters.kind === kind.key}
                  className={`stays-kind${filters.kind === kind.key ? ' stays-kind--on' : ''}`}
                  onClick={() => setFilters((current) => ({ ...current, kind: current.kind === kind.key ? '' : kind.key }))}
                >
                  {kind.label} <small>{kind.count}</small>
                </button>
              ))}
          </div>
          {filtered ? (
            <button
              type="button"
              className="stays-finder-reset"
              onClick={() => {
                setDraft('')
                setFilters({ q: '', destination: '', kind: '' })
              }}
            >
              Clear all
            </button>
          ) : (
            <div className="stays-popular">
              <span>Popular</span>
              {SUGGESTIONS.map((suggestion) => (
                <button type="button" key={suggestion} onClick={() => search(suggestion)}>
                  {suggestion}
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {error && (
        <div className="explore-error stays-error" role="alert">
          {error}{' '}
          <button type="button" className="tourist-link-button" onClick={() => setAttempt((value) => value + 1)}>
            Try again
          </button>
        </div>
      )}
      {!guide && !error && <div className="stay-grid" aria-label="Loading">{[0, 1, 2, 3, 4, 5].map((key) => <div key={key} className="stay-card stay-card--skeleton" />)}</div>}

      {guide && (
        <div className={loading ? 'stays-results stays-results--loading' : 'stays-results'}>
          {!filtered && recognised.length > 0 && (
            <section className="stays-spotlight" aria-labelledby="stays-spotlight-title">
              <span className="stays-eyebrow stays-eyebrow--dark">Recognised in 2026</span>
              <h2 id="stays-spotlight-title">On this year’s world lists</h2>
              <div className="stay-grid stay-grid--two">
                {recognised.map((stay) => (
                  <StayCard key={stay.slug} stay={stay} showDestination onOpenDestination={openDestination} />
                ))}
              </div>
            </section>
          )}

          {areaGroups.map((group) => (
            <section key={group.slug} className="stays-area-group" aria-label={`Where to stay in ${group.name}`}>
              <div className="destination-stays-heading">
                <h2 className="destination-section-title">Where to stay in {group.name}</h2>
                <button type="button" className="tourist-link-button" onClick={() => openDestination(group.slug)}>
                  {group.name} guide →
                </button>
              </div>
              <div className="stay-areas">
                {group.areas.map((area) => (
                  <article key={area.name} className={`stay-area${area.trek_stop ? ' stay-area--trek' : ''}`}>
                    <span className="stay-area-kind">{area.trek_stop ? '🏔️ Lodge stop' : '🏘️ Area'}</span>
                    <h3>{area.name}</h3>
                    <p>{area.description}</p>
                    <span className="stay-area-good">Good for: {area.good_for}</span>
                  </article>
                ))}
              </div>
            </section>
          ))}

          <div className="destination-stays-heading">
            <h2 className="destination-section-title">
              {filtered ? 'Matching stays' : 'All stays'} <small className="stays-count" role="status">{guide.stays.length}</small>
            </h2>
          </div>
          {guide.stays.length === 0 ? (
            <div className="explore-empty">
              <strong>No stays match {filters.q ? `“${filters.q}”` : 'these filters'}.</strong>
              <p>Try a town or trek name, or one of these:</p>
              <div className="explore-chips">
                {SUGGESTIONS.map((suggestion) => (
                  <button type="button" key={suggestion} className="explore-chip" onClick={() => search(suggestion)}>
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="stay-grid">
              {guide.stays.map((stay) => (
                <StayCard key={stay.slug} stay={stay} showDestination={!filters.destination} onOpenDestination={openDestination} />
              ))}
            </div>
          )}

          {destination && (
            <div className="stay-compare">
              <span>Compare more places, prices and dates in {compareTownFor(destination.slug, destination.name)}:</span>
              {compareLinks(compareTownFor(destination.slug, destination.name)).map((link) => (
                <a key={link.label} href={link.url} target="_blank" rel="noopener noreferrer">
                  {link.label} ↗
                </a>
              ))}
            </div>
          )}
          <p className="stay-notice">{guide.notice}</p>
        </div>
      )}
    </TouristShell>
  )
}
