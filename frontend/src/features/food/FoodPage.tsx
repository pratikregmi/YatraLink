import { useEffect, useMemo, useState } from 'react'

import { getFoodGuide, listDestinations, type DestinationSummary, type FoodGuide } from '../explore/api'
import { PhotoCreditLine } from '../explore/PhotoCredit'
import { photoByKey } from '../explore/photos'
import { TouristShell } from '../explore/TouristShell'
import { DishCard } from './DishCard'
import { CATEGORY_ICON } from './dishMeta'
import './food.css'

type FoodPageProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

function readFilters() {
  const params = new URLSearchParams(window.location.search)
  return {
    category: params.get('category') ?? '',
    destination: params.get('destination') ?? '',
    vegOnly: params.get('veg') === '1',
  }
}

export function FoodPage({ navigate, onRequireLogin }: FoodPageProps) {
  const [guide, setGuide] = useState<FoodGuide | null>(null)
  const [destinations, setDestinations] = useState<DestinationSummary[]>([])
  const [error, setError] = useState('')
  const [filters, setFilters] = useState(readFilters)
  const [focus] = useState(() => window.location.hash.replace(/^#dish-/, ''))
  const heroPhoto = photoByKey('food-newari-khaja-set')

  useEffect(() => {
    let active = true
    getFoodGuide()
      .then((data) => active && setGuide(data))
      .catch(() => active && setError('The food guide couldn’t load. Check your connection and try again.'))
    listDestinations()
      .then((data) => active && setDestinations(data))
      .catch(() => undefined)
    return () => {
      active = false
    }
  }, [])

  // Keep filters in the address so a filtered list can be shared or bookmarked.
  useEffect(() => {
    const params = new URLSearchParams()
    if (filters.category) params.set('category', filters.category)
    if (filters.destination) params.set('destination', filters.destination)
    if (filters.vegOnly) params.set('veg', '1')
    const query = params.toString()
    window.history.replaceState({}, '', `/food${query ? `?${query}` : ''}${window.location.hash}`)
  }, [filters])

  useEffect(() => {
    if (!guide || !focus) return
    window.setTimeout(() => document.getElementById(`dish-${focus}`)?.scrollIntoView({ behavior: 'smooth', block: 'center' }), 150)
  }, [guide, focus])

  const dishes = useMemo(
    () =>
      (guide?.dishes ?? []).filter(
        (dish) =>
          (!filters.category || dish.category === filters.category) &&
          (!filters.destination || dish.destinations.some((item) => item.slug === filters.destination)) &&
          (!filters.vegOnly || dish.diet !== 'meat'),
      ),
    [guide, filters],
  )
  const destinationName = destinations.find((item) => item.slug === filters.destination)?.name

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="food">
      <section
        className="food-hero"
        style={heroPhoto ? { backgroundImage: `linear-gradient(90deg, rgba(40, 16, 4, 0.88) 0%, rgba(40, 16, 4, 0.55) 55%, rgba(40, 16, 4, 0.2) 100%), url(${heroPhoto.src})` } : undefined}
      >
        <div>
          <span className="food-eyebrow">Taste of Nepal</span>
          <h1>Food worth travelling for</h1>
          <p>
            From Newari feasts in the old valley towns to momo on every corner and butter tea in the
            mountains: what to eat in Nepal, and where it’s common.
          </p>
        </div>
        {heroPhoto && <PhotoCreditLine photo={heroPhoto} className="photo-credit--on-dark food-hero-credit" />}
      </section>

      <div className="food-filters">
        <div className="food-chips" role="tablist" aria-label="Kind of food">
          <button
            type="button"
            role="tab"
            aria-selected={!filters.category}
            className={`food-chip${!filters.category ? ' food-chip--on' : ''}`}
            onClick={() => setFilters((current) => ({ ...current, category: '' }))}
          >
            All {guide ? <small>{guide.dishes.length}</small> : null}
          </button>
          {guide?.categories.map((category) => (
            <button
              key={category.key}
              type="button"
              role="tab"
              aria-selected={filters.category === category.key}
              className={`food-chip${filters.category === category.key ? ' food-chip--on' : ''}`}
              onClick={() => setFilters((current) => ({ ...current, category: category.key }))}
            >
              <span aria-hidden="true">{CATEGORY_ICON[category.key]}</span> {category.label} <small>{category.count}</small>
            </button>
          ))}
        </div>
        <div className="food-filter-row">
          <select
            value={filters.destination}
            onChange={(event) => setFilters((current) => ({ ...current, destination: event.target.value }))}
            aria-label="Destination"
          >
            <option value="">Anywhere in Nepal</option>
            {destinations.map((destination) => (
              <option key={destination.slug} value={destination.slug}>{destination.name}</option>
            ))}
          </select>
          <label className="food-veg-toggle">
            <input
              type="checkbox"
              checked={filters.vegOnly}
              onChange={(event) => setFilters((current) => ({ ...current, vegOnly: event.target.checked }))}
            />
            Vegetarian options only
          </label>
        </div>
      </div>

      {error && <p className="explore-error" role="alert">{error}</p>}
      {!guide && !error && (
        <div className="food-grid" aria-label="Loading">
          {Array.from({ length: 6 }, (_, index) => <div key={index} className="dish-card dish-card--skeleton" />)}
        </div>
      )}

      {guide && (
        <>
          <p className="food-count" role="status">
            {dishes.length === 0
              ? 'No dishes match these filters.'
              : `${dishes.length} ${dishes.length === 1 ? 'dish' : 'dishes'}${destinationName ? ` common in ${destinationName}` : ''}`}
          </p>
          <div className="food-grid">
            {dishes.map((dish) => (
              <DishCard key={dish.slug} dish={dish} navigate={navigate} highlight={dish.slug === focus} />
            ))}
          </div>
          {dishes.length === 0 && (
            <button type="button" className="tourist-secondary" onClick={() => setFilters({ category: '', destination: '', vegOnly: false })}>
              Clear filters
            </button>
          )}
          <p className="food-note">
            We describe dishes, not restaurants: YatraLink doesn’t rank or recommend places to eat. Ask your
            guide or host where locals go.
          </p>
        </>
      )}
    </TouristShell>
  )
}
