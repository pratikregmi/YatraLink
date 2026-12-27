import { useEffect, useState } from 'react'

import { getLocalSafety, type LocalSafety } from './api'
import { SourceLine } from './SafetyPieces'
import './travel.css'

type Props = { destinationSlug: string; destinationName: string; navigate: (path: string) => void }

/** Emergency numbers, the nearest Tourist Police posts and altitude notes for one destination. */
export function DestinationSafety({ destinationSlug, destinationName, navigate }: Props) {
  const [local, setLocal] = useState<LocalSafety | null>(null)

  useEffect(() => {
    let active = true
    getLocalSafety([destinationSlug])
      .then(([data]) => active && setLocal(data ?? null))
      .catch(() => active && setLocal(null))
    return () => {
      active = false
    }
  }, [destinationSlug])

  if (!local) return null
  const posts = local.tourist_police

  return (
    <section id="safety" className="destination-safety" aria-labelledby="destination-safety-title">
      <h2 className="destination-section-title" id="destination-safety-title">Safety in {destinationName}</h2>
      <div className="destination-safety-grid">
        <div className="destination-safety-call">
          <span>In an emergency</span>
          <a href="tel:1144"><strong>1144</strong> Tourist Police (toll free)</a>
          <a href="tel:100"><strong>100</strong> Police</a>
          <a href="tel:102"><strong>102</strong> Ambulance</a>
        </div>
        {posts.length > 0 && (
          <div className="destination-safety-posts">
            <span>Tourist Police posts here</span>
            <ul>
              {posts.map((post) => (
                <li key={post.place}>
                  {post.phone ? (
                    <a href={`tel:${post.phone.tel}`}>
                      {post.place} · <strong>{post.phone.number}</strong>
                    </a>
                  ) : (
                    <>{post.place}{post.temporary ? ' (temporary post)' : ''}</>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}
        {local.high_altitude && (
          <div className="destination-safety-altitude" role="note">
            <strong>🏔️ High altitude</strong>
            <p>{local.high_altitude_note} Climb slowly and know the warning signs.</p>
            {local.aid_post && (
              <p>
                Nearest rescue clinic: <strong>{local.aid_post.name}</strong>, {local.aid_post.altitude_m.toLocaleString('en-GB')} m. {local.aid_post.note}
              </p>
            )}
            {local.note && <p>{local.note}</p>}
          </div>
        )}
      </div>
      <button type="button" className="tourist-link-button" onClick={() => navigate('/safety')}>
        Altitude sickness, insurance and all emergency numbers →
      </button>
      <SourceLine sources={local.sources} />
    </section>
  )
}
