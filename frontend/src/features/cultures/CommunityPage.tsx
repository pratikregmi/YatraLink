import { useEffect, useState } from 'react'

import { getApiErrorStatus } from '../../lib/api'
import { PhotoCreditLine } from '../explore/PhotoCredit'
import { photoByKey } from '../explore/photos'
import { TouristShell } from '../explore/TouristShell'
import { ZONE_ICON, getCommunity, listCommunities, type Community, type Garment } from './api'
import { CommunityCard } from './CulturesPage'
import { CommunityPhoto } from './CommunityPhoto'
import { AddToTrip } from '../trips/AddToTrip'
import './cultures.css'

type Props = {
  slug: string
  navigate: (path: string) => void
  onRequireLogin: () => void
}

function GarmentList({ title, icon, items }: { title: string; icon: string; items: Garment[] }) {
  if (items.length === 0) return null
  return (
    <div className="culture-dress-col">
      <h3>
        <span aria-hidden="true">{icon}</span> {title}
      </h3>
      <ul>
        {items.map((item) => (
          <li key={item.name}>
            <strong>{item.name}</strong>
            <span>{item.description}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}

export function CommunityPage({ slug, navigate, onRequireLogin }: Props) {
  const [community, setCommunity] = useState<Community | null>(null)
  const [others, setOthers] = useState<Community[]>([])
  const [missing, setMissing] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    getCommunity(slug)
      .then((data) => {
        if (!active) return
        setCommunity(data)
        document.title = `${data.name} culture and traditional dress · YatraOne`
      })
      .catch((loadError) => {
        if (!active) return
        if (getApiErrorStatus(loadError) === 404) setMissing(true)
        else setError('This page couldn’t load. Check your connection and try again.')
      })
    listCommunities()
      .then((data) => active && setOthers(data.filter((item) => item.slug !== slug)))
      .catch(() => undefined)
    return () => {
      active = false
    }
  }, [slug])

  const go = (path: string) => {
    navigate(path)
    window.scrollTo({ top: 0 })
  }
  const photo = community?.photo ? photoByKey(community.photo) : undefined
  const gallery = (community?.gallery ?? []).flatMap((key) => photoByKey(key) ?? [])
  const related = community ? [...others.filter((item) => item.zone === community.zone), ...others.filter((item) => item.zone !== community.zone)].slice(0, 3) : []

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="cultures">
      <nav className="explore-breadcrumb" aria-label="Breadcrumb">
        <button type="button" onClick={() => go('/cultures')}>People and culture</button>
        <span aria-hidden="true">/</span>
        <span>{community?.name ?? (missing ? 'Not found' : '…')}</span>
      </nav>

      {missing && (
        <div className="explore-empty explore-empty--page">
          <strong>We don’t have a page for this community yet.</strong>
          <button type="button" className="tourist-primary" onClick={() => go('/cultures')}>See all communities</button>
        </div>
      )}
      {error && <p className="explore-error" role="alert">{error}</p>}

      {community && (
        <article className="culture-page">
          <header className="culture-intro">
            <figure className="culture-intro-media">
              <CommunityPhoto community={community} eager />
              {photo && (
                <figcaption>
                  <PhotoCreditLine photo={photo} />
                </figcaption>
              )}
            </figure>
            <div className="culture-intro-text">
              <span className="culture-zone-pill culture-zone-pill--light">
                <span aria-hidden="true">{ZONE_ICON[community.zone]}</span> {community.zone_label}
              </span>
              <h1>{community.name}</h1>
              {community.self_name !== community.name && <p className="culture-self-name">They call themselves <strong>{community.self_name}</strong></p>}
              <p className="culture-lede">{community.intro}</p>
              <dl className="culture-facts">
                <div>
                  <dt>Where many live</dt>
                  <dd>{community.homeland}</dd>
                </div>
                <div>
                  <dt>Language</dt>
                  <dd>{community.language}</dd>
                </div>
              </dl>
              <AddToTrip kind="culture" refId={community.slug} name={`${community.name} culture`} />
            </div>
          </header>

          <section className="culture-section" aria-labelledby="dress-title">
            <h2 id="dress-title">Traditional dress</h2>
            <p className="culture-note">{community.worn_today}</p>
            <div className="culture-dress">
              <GarmentList title="Women" icon="👘" items={community.women} />
              <GarmentList title="Men" icon="🧣" items={community.men} />
            </div>
            {community.ornaments && (
              <p className="culture-ornaments">
                <span aria-hidden="true">💍</span>
                <span>
                  <strong>Jewellery and ornaments.</strong> {community.ornaments}
                </span>
              </p>
            )}
          </section>

          {gallery.length > 0 && (
            <section className="culture-section" aria-labelledby="gallery-title">
              <h2 id="gallery-title">In pictures</h2>
              <div className="culture-gallery">
                {gallery.map((item) => (
                  <figure key={item.key}>
                    <img src={item.src} alt={item.caption} loading="lazy" decoding="async" />
                    <figcaption>
                      <PhotoCreditLine photo={item} />
                    </figcaption>
                  </figure>
                ))}
              </div>
            </section>
          )}

          <section className="culture-section" aria-labelledby="festivals-title">
            <h2 id="festivals-title">Festivals</h2>
            <div className="culture-festivals">
              {community.festivals.map((festival) => (
                <div className="culture-festival" key={festival.name}>
                  <span className="culture-festival-when">{festival.when}</span>
                  <strong>{festival.name}</strong>
                  <p>{festival.description}</p>
                </div>
              ))}
            </div>
          </section>

          {community.arts.length > 0 && (
            <section className="culture-section" aria-labelledby="arts-title">
              <h2 id="arts-title">Music, dance and craft</h2>
              <ul className="culture-arts">
                {community.arts.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </section>
          )}

          {(community.meet_note || community.destinations.length > 0 || community.food_category) && (
            <section className="culture-section culture-visit" aria-labelledby="visit-title">
              <h2 id="visit-title">Share in it on your trip</h2>
              {community.meet_note && <p>{community.meet_note}</p>}
              <p className="culture-respect">Always ask before photographing people, and dress modestly at ceremonies and temples.</p>
              <div className="culture-visit-actions">
                {community.destinations.map((place) => (
                  <button type="button" key={place.slug} className="tourist-secondary" onClick={() => go(`/explore/${place.slug}`)}>
                    Explore {place.name} →
                  </button>
                ))}
                {community.food_category && (
                  <button type="button" className="tourist-secondary" onClick={() => go(`/food?category=${community.food_category}`)}>
                    <span aria-hidden="true">🍲</span> Taste {community.name} food
                  </button>
                )}
              </div>
            </section>
          )}

          <section className="culture-sources" aria-labelledby="sources-title">
            <h2 id="sources-title">Sources</h2>
            <ul>
              {community.sources.map((source) => (
                <li key={source.url}>
                  <a href={source.url} target="_blank" rel="noreferrer noopener">
                    {source.label}
                  </a>
                </li>
              ))}
            </ul>
          </section>

          {related.length > 0 && (
            <section className="culture-related">
              <h2>Meet more of Nepal</h2>
              <div className="culture-grid culture-grid--compact">
                {related.map((item) => (
                  <CommunityCard key={item.slug} community={item} onOpen={() => go(`/cultures/${item.slug}`)} />
                ))}
              </div>
            </section>
          )}
        </article>
      )}
    </TouristShell>
  )
}
