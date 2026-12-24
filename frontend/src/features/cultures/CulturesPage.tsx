import { useEffect, useState } from 'react'

import { photoByKey } from '../explore/photos'
import { TouristShell } from '../explore/TouristShell'
import { ZONES, ZONE_ICON, listCommunities, type Community, type Zone } from './api'
import { CommunityPhoto } from './CommunityPhoto'
import './cultures.css'

type Props = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

function readZone(): Zone | '' {
  const value = new URLSearchParams(window.location.search).get('zone')
  return ZONES.some(([zone]) => zone === value) ? (value as Zone) : ''
}

export function CommunityCard({ community, onOpen }: { community: Community; onOpen: () => void }) {
  const festival = community.festivals[0]
  return (
    <article className="culture-card">
      <div className="culture-card-media">
        <CommunityPhoto community={community} />
        <div className="culture-card-shade" />
        <span className="culture-zone-pill">
          <span aria-hidden="true">{ZONE_ICON[community.zone]}</span> {community.zone_label}
        </span>
        <div className="culture-card-title">
          <h2>
            <button type="button" onClick={onOpen}>
              {community.name}
            </button>
          </h2>
          {community.self_name !== community.name && <span>They call themselves {community.self_name}</span>}
        </div>
      </div>
      <div className="culture-card-body">
        <p>{community.tagline}</p>
        {festival && (
          <span className="culture-card-festival">
            <span aria-hidden="true">🎉</span> {festival.name} · {festival.when}
          </span>
        )}
      </div>
    </article>
  )
}

export function CulturesPage({ navigate, onRequireLogin }: Props) {
  const [communities, setCommunities] = useState<Community[] | null>(null)
  const [error, setError] = useState('')
  const [zone, setZone] = useState<Zone | ''>(readZone)
  const hero = photoByKey('culture-gurung')

  useEffect(() => {
    document.title = 'People and culture of Nepal · YatraOne'
    let active = true
    listCommunities()
      .then((data) => active && setCommunities(data))
      .catch(() => active && setError('This page couldn’t load. Check your connection and try again.'))
    return () => {
      active = false
    }
  }, [])

  useEffect(() => {
    window.history.replaceState({}, '', `/cultures${zone ? `?zone=${zone}` : ''}`)
  }, [zone])

  const shown = communities?.filter((item) => !zone || item.zone === zone) ?? []
  const open = (slug: string) => {
    navigate(`/cultures/${slug}`)
    window.scrollTo({ top: 0 })
  }

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="cultures">
      <section
        className="culture-hero"
        style={hero ? { backgroundImage: `linear-gradient(100deg, rgba(58, 14, 20, 0.9) 0%, rgba(58, 14, 20, 0.62) 50%, rgba(58, 14, 20, 0.15) 100%), url(${hero.src})` } : undefined}
      >
        <div>
          <span className="culture-eyebrow">People of Nepal</span>
          <h1>Faces, festivals and traditional dress</h1>
          <p>
            Nepal is home to more than 100 ethnic groups, each with its own language, customs and dress. Meet ten of them, the clothes
            they wear on festival days, and where you can share in their celebrations.
          </p>
        </div>
      </section>

      <nav className="culture-zones" aria-label="Filter by landscape">
        <button type="button" className={!zone ? 'is-on' : ''} aria-pressed={!zone} onClick={() => setZone('')}>
          All
        </button>
        {ZONES.map(([value, label]) => (
          <button type="button" key={value} className={zone === value ? 'is-on' : ''} aria-pressed={zone === value} onClick={() => setZone(value)}>
            <span aria-hidden="true">{ZONE_ICON[value]}</span> {label}
          </button>
        ))}
      </nav>

      {error && <p className="explore-error" role="alert">{error}</p>}
      {!communities && !error && <div className="culture-grid culture-grid--loading" aria-hidden="true">{Array.from({ length: 6 }, (_, i) => <div key={i} className="culture-card culture-card--ghost" />)}</div>}

      {communities && (
        <div className="culture-grid">
          {shown.map((community) => (
            <CommunityCard key={community.slug} community={community} onOpen={() => open(community.slug)} />
          ))}
        </div>
      )}

      <p className="culture-footnote">
        Traditional dress is mostly worn for festivals, weddings and cultural programmes; day to day, most people wear modern clothes.
        Each page lists its sources. Photos are freely licensed and credited on the{' '}
        <button type="button" className="tourist-link-button" onClick={() => navigate('/credits')}>
          photo credits
        </button>{' '}
        page.
      </p>
    </TouristShell>
  )
}
