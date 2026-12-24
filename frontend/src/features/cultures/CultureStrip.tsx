import { useEffect, useState } from 'react'

import { ZONE_ICON, listCommunities, type Community } from './api'
import { CommunityPhoto } from './CommunityPhoto'
import './cultures.css'

/** "People and culture here" on a destination page. Renders nothing when no community is linked. */
export function CultureStrip({ destinationSlug, destinationName, navigate }: { destinationSlug: string; destinationName: string; navigate: (path: string) => void }) {
  const [items, setItems] = useState<Community[]>([])

  useEffect(() => {
    let active = true
    listCommunities(destinationSlug)
      .then((data) => active && setItems(data))
      .catch(() => undefined)
    return () => {
      active = false
    }
  }, [destinationSlug])

  if (items.length === 0) return null
  const go = (path: string) => {
    navigate(path)
    window.scrollTo({ top: 0 })
  }

  return (
    <section className="culture-strip" aria-labelledby="culture-strip-title">
      <div className="culture-strip-head">
        <h2 id="culture-strip-title">People and culture in {destinationName}</h2>
        <button type="button" className="tourist-link-button" onClick={() => go('/cultures')}>
          All communities →
        </button>
      </div>
      <div className="culture-strip-list">
        {items.map((item) => (
          <button type="button" key={item.slug} className="culture-strip-item" onClick={() => go(`/cultures/${item.slug}`)}>
            <CommunityPhoto community={item} />
            <span>
              <strong>{item.name}</strong>
              <small>
                <span aria-hidden="true">{ZONE_ICON[item.zone]}</span> {item.tagline}
              </small>
            </span>
          </button>
        ))}
      </div>
    </section>
  )
}
