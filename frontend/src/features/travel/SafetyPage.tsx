import { useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { isNetworkError } from '../../lib/offline'
import { TouristShell } from '../explore/TouristShell'
import { formatChecked, getLocalSafety, getSafety, type LocalSafety, type SafetyOverview } from './api'
import { PhoneLink, SourceLine } from './SafetyPieces'
import './travel.css'

type SafetyPageProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

const SECTION_ICON: Record<string, string> = { altitude: '🏔️', trekking: '🥾', insurance: '🚁', monsoon: '🌧️' }
// Places with Tourist Police posts listed by Nepal Police, in the order travelers usually meet them.
const POST_PLACES = ['kathmandu', 'patan', 'bhaktapur', 'nagarkot', 'pokhara', 'annapurna-region', 'manang', 'mustang', 'everest-region', 'chitwan', 'lumbini', 'bandipur']

export function SafetyPage({ navigate, onRequireLogin }: SafetyPageProps) {
  const [data, setData] = useState<SafetyOverview | null>(null)
  const [places, setPlaces] = useState<LocalSafety[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    document.title = 'Safety and emergency numbers · YatraOne'
    getSafety()
      .then(setData)
      .catch((loadError) =>
        setError(isNetworkError(loadError) ? 'You’re offline and this page wasn’t saved yet. In an emergency, dial 1144 for the Tourist Police or 100 for the police.' : getApiErrorMessage(loadError, 'Could not load safety information.')),
      )
    getLocalSafety(POST_PLACES).then(setPlaces).catch(() => setPlaces([]))
  }, [])

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="explore">
      <section className="permits-page safety-page">
        <header className="permits-hero safety-hero">
          <span className="explore-eyebrow">Stay safe</span>
          <h1>Safety and emergency numbers</h1>
          <p>Who to call, how to avoid altitude sickness, and what to sort out before you trek. Opened once, this page also works offline.</p>
        </header>

        {error && <p className="explore-error" role="alert">{error}</p>}
        {!data && !error && <div className="explore-skeleton-grid">{[0, 1, 2].map((key) => <span key={key} />)}</div>}

        {data && (
          <>
            <section aria-labelledby="emergency-title" className="safety-emergency">
              <h2 className="destination-section-title" id="emergency-title">In an emergency</h2>
              <div className="safety-phones">
                {data.emergency_numbers.map((phone) => (
                  <PhoneLink key={phone.label} phone={phone} />
                ))}
              </div>
              <div className="safety-offices">
                <PhoneLink phone={data.tourist_police_office} />
                <PhoneLink phone={data.rescue_office} />
              </div>
              <SourceLine sources={data.emergency_sources} />
            </section>

            <p className="travel-notice">
              {data.notice} <span>Checked {formatChecked(data.checked)}.</span>
            </p>

            {data.sections.map((section) => (
              <section key={section.slug} id={`safety-${section.slug}`} className="safety-section" aria-labelledby={`safety-${section.slug}-title`}>
                <h2 className="destination-section-title" id={`safety-${section.slug}-title`}>
                  <span aria-hidden="true">{SECTION_ICON[section.slug] ?? 'ℹ️'} </span>
                  {section.title}
                </h2>
                <div className={section.warnings.length ? 'safety-section-body safety-section-body--split' : 'safety-section-body'}>
                  <ul className="safety-points">
                    {section.points.map((point) => (
                      <li key={point}>{point}</li>
                    ))}
                  </ul>
                  {section.warnings.length > 0 && (
                    <aside className="safety-warning" role="note">
                      <strong>⚠️ {section.warning_title}</strong>
                      <ul>
                        {section.warnings.map((warning) => (
                          <li key={warning}>{warning}</li>
                        ))}
                      </ul>
                      <p>Don’t wait for morning. Descend with someone and get help.</p>
                    </aside>
                  )}
                </div>
                {section.slug === 'trekking' && (
                  <button type="button" className="tourist-link-button" onClick={() => navigate('/permits')}>
                    Permits, fees and the licensed guide rule →
                  </button>
                )}
                <SourceLine sources={section.sources} />
              </section>
            ))}

            {places.length > 0 && (
              <section aria-labelledby="posts-title" className="safety-section">
                <h2 className="destination-section-title" id="posts-title">
                  <span aria-hidden="true">👮 </span>Tourist Police posts
                </h2>
                <div className="safety-post-grid">
                  {places.map((place) => (
                    <article key={place.destination.slug} className="safety-post-card">
                      <button type="button" className="safety-post-place" onClick={() => navigate(`/explore/${place.destination.slug}`)}>
                        {place.destination.name}
                      </button>
                      <ul>
                        {place.tourist_police.map((post) => (
                          <li key={post.place}>
                            {post.phone ? (
                              <a href={`tel:${post.phone.tel}`}>
                                {post.place} <strong>{post.phone.number}</strong>
                              </a>
                            ) : (
                              <span>
                                {post.place}
                                {post.temporary ? ' (temporary post)' : ''}
                              </span>
                            )}
                          </li>
                        ))}
                      </ul>
                    </article>
                  ))}
                </div>
                <p className="travel-source-line">Nepal Police list no number for some posts. For those, use the 1144 hotline. Source: Nepal Police.</p>
              </section>
            )}
          </>
        )}
      </section>
    </TouristShell>
  )
}
