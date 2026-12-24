import { useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { TouristShell } from '../explore/TouristShell'
import { formatChecked, getTravelOverview, MONTHS, type TravelOverview } from './api'
import { PermitCard } from './PermitCard'
import './travel.css'

type PermitsPageProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

const SEASON_ICON: Record<string, string> = { Spring: '🌸', Monsoon: '🌧️', Autumn: '🍂', Winter: '❄️' }

const GROUPS: { title: string; kinds: string[] }[] = [
  { title: 'Trekking permits', kinds: ['conservation', 'trekking', 'local', 'restricted'] },
  { title: 'National parks', kinds: ['park'] },
  { title: 'Heritage cities', kinds: ['heritage'] },
]

function monthRange(months: number[]) {
  return months.length === 1 ? MONTHS[months[0] - 1] : `${MONTHS[months[0] - 1]} to ${MONTHS[months[months.length - 1] - 1]}`
}

export function PermitsPage({ navigate, onRequireLogin }: PermitsPageProps) {
  const [data, setData] = useState<TravelOverview | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    getTravelOverview()
      .then(setData)
      .catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load permits and seasons.')))
  }, [])

  const openPlace = (slug: string) => {
    navigate(`/explore/${slug}#travel-info`)
    window.scrollTo({ top: 0 })
  }

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="explore">
      <section className="permits-page">
        <header className="permits-hero">
          <span className="explore-eyebrow">Plan ahead</span>
          <h1>Permits, entry fees and seasons</h1>
          <p>What you need for Nepal’s treks, national parks and old cities, and when each season comes.</p>
        </header>

        {error && <p className="explore-error" role="alert">{error}</p>}
        {!data && !error && <div className="explore-skeleton-grid">{[0, 1, 2].map((key) => <span key={key} />)}</div>}

        {data && (
          <>
            <section aria-labelledby="seasons-title">
              <h2 className="destination-section-title" id="seasons-title">Seasons</h2>
              <p className="permits-intro">{data.season_intro}</p>
              <div className="season-grid">
                {data.seasons.map((season) => (
                  <article key={season.name} className={`season-card season-card--${season.name.toLowerCase()}`}>
                    <span className="season-card-icon" aria-hidden="true">{SEASON_ICON[season.name] ?? '📅'}</span>
                    <h3>{season.name}</h3>
                    <span className="season-card-months">{monthRange(season.months)}</span>
                    <p>{season.description}</p>
                  </article>
                ))}
              </div>
              <p className="travel-source-line">
                Sources:{' '}
                {data.season_sources.map((source, index) => (
                  <span key={source.url}>
                    {index > 0 && ' · '}
                    <a href={source.url} target="_blank" rel="noopener noreferrer">{source.label}</a>
                  </span>
                ))}
              </p>
            </section>

            <div className="travel-guide-rule" role="note">
              <strong><span aria-hidden="true">🧭 </span>Licensed guide rule</strong>
              <p>{data.guide_rule.text}</p>
              {data.guide_rule.exception && <p className="travel-guide-rule-exception">{data.guide_rule.exception}</p>}
              <details className="permit-card-sources">
                <summary>Sources ({data.guide_rule.sources.length})</summary>
                <ul>
                  {data.guide_rule.sources.map((source) => (
                    <li key={source.url}><a href={source.url} target="_blank" rel="noopener noreferrer">{source.label} ↗</a></li>
                  ))}
                </ul>
              </details>
            </div>

            <p className="travel-notice">
              {data.notice} <span>Checked {formatChecked(data.checked)}.</span>
            </p>

            {GROUPS.map((group) => {
              const permits = data.permits.filter((permit) => group.kinds.includes(permit.kind))
              if (permits.length === 0) return null
              return (
                <section key={group.title} aria-label={group.title}>
                  <h2 className="destination-section-title">{group.title}</h2>
                  <div className="permit-grid permit-grid--wide">
                    {permits.map((permit) => (
                      <PermitCard key={permit.slug} permit={permit} showPlaces onOpenPlace={openPlace} />
                    ))}
                  </div>
                </section>
              )
            })}
          </>
        )}
      </section>
    </TouristShell>
  )
}
