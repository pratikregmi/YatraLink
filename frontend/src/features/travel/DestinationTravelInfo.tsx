import { useEffect, useState } from 'react'

import { formatChecked, getDestinationTravelInfo, type DestinationTravelInfo as Info } from './api'
import { MonthStrip } from './MonthStrip'
import { PermitCard } from './PermitCard'
import './travel.css'

type Props = {
  destinationSlug: string
  destinationName: string
  navigate: (path: string) => void
}

/** When to go, plus the permits and entry fees a destination needs. */
export function DestinationTravelInfo({ destinationSlug, destinationName, navigate }: Props) {
  const [info, setInfo] = useState<Info | null>(null)
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let active = true
    getDestinationTravelInfo(destinationSlug)
      .then((data) => active && setInfo(data))
      .catch(() => active && setFailed(true))
    return () => {
      active = false
    }
  }, [destinationSlug])

  if (failed || !info) return null
  const { season } = info
  const climate = season.climate

  return (
    <section id="travel-info" className="travel-info" aria-labelledby="travel-info-title">
      <h2 className="destination-section-title" id="travel-info-title">When to go, permits and fees</h2>

      <div className="travel-season">
        <MonthStrip months={season.months} />
        <p className="travel-season-best">{season.best_time}</p>
        {season.note && <p className="travel-season-note">{season.note}</p>}
        {climate && (
          <dl className="travel-climate" aria-label={`Average weather in ${destinationName}`}>
            <div>
              <dt>Peak summer (May to July)</dt>
              <dd>
                {Math.round(climate.summer_min)}–{Math.round(climate.summer_max)}°C · average rainfall {Math.round(climate.summer_rain)} mm
              </dd>
            </div>
            <div>
              <dt>Winter (Dec to Feb)</dt>
              <dd>
                {Math.round(climate.winter_min)}–{Math.round(climate.winter_max)}°C · average rainfall {Math.round(climate.winter_rain)} mm
              </dd>
            </div>
          </dl>
        )}
        <p className="travel-source-line">
          Season facts:{' '}
          {season.sources.map((source, index) => (
            <span key={source.url}>
              {index > 0 && ' · '}
              <a href={source.url} target="_blank" rel="noopener noreferrer">{source.label}</a>
            </span>
          ))}
        </p>
      </div>

      {info.guide_rule && (
        <div className="travel-guide-rule" role="note">
          <strong><span aria-hidden="true">🧭 </span>Licensed guide rule</strong>
          <p>{info.guide_rule.text}</p>
          {info.guide_rule.exception && <p className="travel-guide-rule-exception">{info.guide_rule.exception}</p>}
          <details className="permit-card-sources">
            <summary>Sources ({info.guide_rule.sources.length})</summary>
            <ul>
              {info.guide_rule.sources.map((source) => (
                <li key={source.url}><a href={source.url} target="_blank" rel="noopener noreferrer">{source.label} ↗</a></li>
              ))}
            </ul>
          </details>
        </div>
      )}

      {info.permits.length > 0 ? (
        <>
          <div className="permit-grid">
            {info.permits.map((permit) => <PermitCard key={permit.slug} permit={permit} />)}
          </div>
          <p className="travel-notice">
            {info.notice} <span>Checked {formatChecked(info.checked)}.</span>
          </p>
        </>
      ) : (
        <p className="travel-no-permits">
          We don’t know of a permit or entry fee for {destinationName} itself. Some temples, museums and sights inside charge their own tickets.
        </p>
      )}

      <button
        type="button"
        className="tourist-link-button"
        onClick={() => {
          navigate('/permits')
          window.scrollTo({ top: 0 })
        }}
      >
        All permits and seasons in Nepal →
      </button>
    </section>
  )
}
