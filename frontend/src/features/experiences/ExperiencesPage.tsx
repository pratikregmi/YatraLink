import { useEffect, useMemo, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { listDestinations, type DestinationSummary } from '../explore/api'
import { TrustBadge } from '../explore/GuideCard'
import { TouristShell } from '../explore/TouristShell'
import { formatRupees } from '../rentals/api'
import {
  CATEGORY_LABEL,
  CATEGORY_MARK,
  describeWeekdays,
  formatDuration,
  listExperiences,
  WEEKDAYS,
  WEEKDAY_NAMES,
  type Experience,
  type ExperienceCategory,
} from './api'
import '../explore/explore-guide.css'
import './experiences.css'

type ExperiencesPageProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

const CATEGORIES = Object.keys(CATEGORY_LABEL) as ExperienceCategory[]

type Filters = { destination: string; category: ExperienceCategory | ''; day: number | null }

function readFilters(): Filters {
  const params = new URLSearchParams(window.location.search)
  const category = params.get('category') as ExperienceCategory | null
  const day = Number(params.get('day'))
  return {
    destination: params.get('destination') ?? '',
    category: category && CATEGORIES.includes(category) ? category : '',
    day: params.has('day') && Number.isInteger(day) && day >= 0 && day <= 6 ? day : null,
  }
}

function writeFilters(filters: Filters) {
  const params = new URLSearchParams()
  if (filters.destination) params.set('destination', filters.destination)
  if (filters.category) params.set('category', filters.category)
  if (filters.day !== null) params.set('day', String(filters.day))
  const query = params.toString()
  window.history.replaceState({}, '', `/experiences${query ? `?${query}` : ''}`)
}

/** One listing, drawn as a ticket: a stub with the price, a perforation, then the details. */
export function ExperienceTicket({ item, onOpen }: { item: Experience; onOpen: () => void }) {
  return (
    <article className="xp-ticket">
      <div className="xp-ticket-stub">
        <span className="xp-ticket-mark" aria-hidden="true">{CATEGORY_MARK[item.category]}</span>
        <strong>{formatRupees(item.price_per_person)}</strong>
        <span>per person</span>
        <small>{formatDuration(item.duration_minutes)}</small>
      </div>
      <div className="xp-ticket-body">
        <span className="xp-ticket-kind">
          {item.category_label} · {item.destination.name}
        </span>
        <h3>
          <button type="button" onClick={onOpen}>
            {item.title}
          </button>
        </h3>
        <p>{item.summary}</p>
        <div className="xp-ticket-days" aria-label={`Runs ${describeWeekdays(item.weekdays)}`}>
          {WEEKDAYS.map((label, day) => (
            <span key={label} className={item.weekdays.includes(day) ? 'is-on' : ''} aria-hidden="true">
              {label[0]}
            </span>
          ))}
          <small>
            {describeWeekdays(item.weekdays)}
            {item.start_time ? ` · starts ${item.start_time}` : ''} · up to {item.max_group}
          </small>
        </div>
        <div className="xp-ticket-guide">
          <span>
            With <strong>{item.guide.name}</strong>
            {item.guide.languages.length > 0 ? ` · speaks ${item.guide.languages.slice(0, 3).join(', ')}` : ''}
          </span>
          <TrustBadge level={item.trust_level} />
        </div>
      </div>
      <button type="button" className="xp-ticket-go" onClick={onOpen} aria-label={`See ${item.title}`}>
        <span aria-hidden="true">→</span>
      </button>
    </article>
  )
}

export function ExperiencesPage({ navigate, onRequireLogin }: ExperiencesPageProps) {
  const { user } = useAuth()
  const [filters, setFilters] = useState<Filters>(readFilters)
  const [destinations, setDestinations] = useState<DestinationSummary[]>([])
  const [items, setItems] = useState<Experience[] | null>(null)
  const [error, setError] = useState('')
  const isGuide = user?.role === 'LOCAL_GUIDE' || user?.role === 'PROVIDER'

  useEffect(() => {
    document.title = 'Local experiences · YatraOne'
    listDestinations()
      .then(setDestinations)
      .catch(() => setDestinations([]))
  }, [])

  useEffect(() => {
    let active = true
    listExperiences({ destination: filters.destination, category: filters.category })
      .then((data) => {
        if (!active) return
        setItems(data)
        setError('')
      })
      .catch((loadError) => active && setError(getApiErrorMessage(loadError, 'Could not load experiences.')))
    return () => {
      active = false
    }
  }, [filters.destination, filters.category])

  const update = (next: Partial<Filters>) => {
    const merged = { ...filters, ...next }
    writeFilters(merged)
    setFilters(merged)
  }

  // The weekday filter is applied here: the list is small and comes from one request.
  const shown = useMemo(
    () => (items ?? []).filter((item) => filters.day === null || item.weekdays.includes(filters.day)),
    [items, filters.day],
  )
  const hasFilters = Boolean(filters.destination || filters.category || filters.day !== null)
  const placeName = destinations.find((item) => item.slug === filters.destination)?.name

  const open = (item: Experience) => {
    navigate(`/experiences/${item.id}`)
    window.scrollTo({ top: 0 })
  }

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="experiences" tone="paper">
      <div className="guidebook xp">
        <header className="xp-masthead">
          <p className="gb-kicker">Made by local hands</p>
          <h1>
            Learn something <em>from</em> someone who lives here.
          </h1>
          <p className="xp-lede">
            Cook, carve, walk and sit with local guides in small groups. Each listing is written by the guide who runs it and checked by
            our team before it appears here.
          </p>
        </header>

        <section className="xp-controls" aria-label="Filter experiences">
          <div className="xp-week" role="group" aria-label="Which day are you free?">
            <span className="xp-week-label">Free on</span>
            <button type="button" className={filters.day === null ? 'is-on' : ''} aria-pressed={filters.day === null} onClick={() => update({ day: null })}>
              Any day
            </button>
            {WEEKDAYS.map((label, day) => (
              <button
                type="button"
                key={label}
                className={filters.day === day ? 'is-on' : ''}
                aria-pressed={filters.day === day}
                aria-label={WEEKDAY_NAMES[day]}
                onClick={() => update({ day: filters.day === day ? null : day })}
              >
                {label}
              </button>
            ))}
          </div>

          <label className="xp-where">
            <span>in</span>
            <select value={filters.destination} onChange={(event) => update({ destination: event.target.value })}>
              <option value="">anywhere in Nepal</option>
              {destinations.map((item) => (
                <option key={item.slug} value={item.slug}>
                  {item.name}
                </option>
              ))}
            </select>
          </label>

          <div className="xp-stamps" role="group" aria-label="Kind of experience">
            {CATEGORIES.map((category) => (
              <button
                type="button"
                key={category}
                className={filters.category === category ? 'is-on' : ''}
                aria-pressed={filters.category === category}
                onClick={() => update({ category: filters.category === category ? '' : category })}
              >
                <span aria-hidden="true">{CATEGORY_MARK[category]}</span>
                {CATEGORY_LABEL[category]}
              </button>
            ))}
          </div>
        </section>

        {error && (
          <p className="explore-error" role="alert">
            {error}
          </p>
        )}

        {items === null && !error && (
          <div className="xp-list" aria-hidden="true">
            <div className="xp-ticket xp-ticket--ghost" />
            <div className="xp-ticket xp-ticket--ghost" />
          </div>
        )}

        {items !== null && (
          <>
            <div className="xp-count">
              <span>
                {shown.length} {shown.length === 1 ? 'experience' : 'experiences'}
                {filters.day !== null ? ` on ${WEEKDAY_NAMES[filters.day]}s` : ''}
                {placeName ? ` in ${placeName}` : ''}
              </span>
              {hasFilters && (
                <button
                  type="button"
                  className="xp-clear"
                  onClick={() => update({ destination: '', category: '', day: null })}
                >
                  Clear filters
                </button>
              )}
            </div>

            {shown.length > 0 ? (
              <div className="xp-list">
                {shown.map((item) => (
                  <ExperienceTicket key={item.id} item={item} onOpen={() => open(item)} />
                ))}
              </div>
            ) : (
              <div className="xp-blank">
                <div className="xp-blank-ticket" aria-hidden="true">
                  <span>ADMIT ONE</span>
                </div>
                <div>
                  <h2>{hasFilters ? 'Nothing matches yet.' : 'No experiences listed yet.'}</h2>
                  <p>
                    {hasFilters
                      ? 'Try another day, place or kind of experience.'
                      : 'Local guides are starting to add them. Each one is checked by our team before it shows here.'}
                  </p>
                  {isGuide ? (
                    <button type="button" className="xp-cta" onClick={() => navigate('/guide')}>
                      List an experience from your dashboard
                    </button>
                  ) : !user ? (
                    <button type="button" className="xp-cta xp-cta--quiet" onClick={() => navigate('/guide/signup')}>
                      Are you a local guide? Join and list one
                    </button>
                  ) : null}
                </div>
              </div>
            )}
          </>
        )}
      </div>
    </TouristShell>
  )
}
