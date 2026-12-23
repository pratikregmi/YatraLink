import type { Highlight, Place } from './api'
import '../food/food.css'

const KIND_ICON: Record<Highlight['kind'], string> = {
  views: '🏔️',
  culture: '🪔',
  festival: '🎉',
  food: '🍲',
  walk: '🚶',
  hike: '🥾',
  wildlife: '🦏',
  adventure: '🪂',
  crafts: '🏺',
}

type DestinationHighlightsProps = {
  highlights: Highlight[]
  places: Place[]
  onShowPlace: (place: Place) => void
}

export function DestinationHighlights({ highlights, places, onShowPlace }: DestinationHighlightsProps) {
  return (
    <div className="destination-highlights">
      {highlights.map((item) => {
        const place = places.find((candidate) => candidate.slug === item.place_slug)
        return (
          <article key={item.title} className="highlight-card">
            <div className="highlight-card-top">
              <span className="highlight-card-icon" aria-hidden="true">{KIND_ICON[item.kind] ?? '✨'}</span>
              <div>
                <h3>{item.title}</h3>
                <span className="highlight-card-when">{item.when}</span>
              </div>
            </div>
            <p>{item.description}</p>
            {place && (
              <button type="button" className="tourist-link-button" onClick={() => onShowPlace(place)}>
                📍 {place.name} on the map
              </button>
            )}
          </article>
        )
      })}
    </div>
  )
}
