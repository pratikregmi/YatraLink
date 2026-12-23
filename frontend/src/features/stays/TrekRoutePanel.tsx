import type { Place, TrekRoute } from '../explore/api'
import { formatAltitude, formatSourceDate } from './links'

type TrekRoutePanelProps = {
  route: TrekRoute
  /** The destination being viewed: its stages link to the map, others to their page. */
  destinationSlug: string
  places: Place[]
  onShowPlace: (place: Place) => void
  onOpenDestination: (slug: string, placeSlug?: string) => void
}

export function TrekRoutePanel({ route, destinationSlug, places, onShowPlace, onOpenDestination }: TrekRoutePanelProps) {
  const highest = Math.max(...route.stages.map((stage) => stage.altitude_m ?? 0))

  return (
    <section className="trek-route" aria-labelledby={`route-${route.slug}`}>
      <div className="trek-route-head">
        <span className="trek-route-eyebrow">Trek route</span>
        <h3 id={`route-${route.slug}`}>{route.name}</h3>
        <p>{route.summary}</p>
      </div>

      <ol className="trek-route-stages">
        {route.stages.map((stage) => {
          const here = stage.destination === destinationSlug
          const place = here ? places.find((candidate) => candidate.slug === stage.place_slug) : undefined
          const elsewhere = !here && stage.destination
          return (
            <li
              key={stage.name}
              className={`trek-stage${stage.side_trip ? ' trek-stage--side' : ''}${stage.sleep ? '' : ' trek-stage--pass'}${stage.altitude_m === highest ? ' trek-stage--high' : ''}`}
            >
              <span className="trek-stage-dot" aria-hidden="true" />
              <div className="trek-stage-body">
                <div className="trek-stage-title">
                  <strong>{stage.name}</strong>
                  {stage.altitude_m !== null && <span className="trek-stage-alt">{formatAltitude(stage.altitude_m, stage.approximate)}</span>}
                  {stage.side_trip && <span className="trek-stage-tag">Side trek</span>}
                  {!stage.sleep && <span className="trek-stage-tag trek-stage-tag--day">Day visit, no lodges</span>}
                </div>
                <p>{stage.note}</p>
                {place && (
                  <button type="button" className="tourist-link-button" onClick={() => onShowPlace(place)}>
                    📍 Show on map
                  </button>
                )}
                {elsewhere && (
                  <button type="button" className="tourist-link-button" onClick={() => onOpenDestination(stage.destination, stage.place_slug)}>
                    {route.destinations.find((item) => item.slug === stage.destination)?.name ?? 'Open'} →
                  </button>
                )}
              </div>
            </li>
          )
        })}
      </ol>

      <div className="trek-route-notes">
        {route.notes.map((note) => (
          <div key={note.title} className="trek-route-note">
            <strong>{note.title}</strong>
            <p>{note.text}</p>
            {note.sources.length > 0 && (
              <span className="trek-route-sources">
                Source:{' '}
                {note.sources.map((source, index) => (
                  <span key={source.url}>
                    {index > 0 && ' · '}
                    <a href={source.url} target="_blank" rel="noopener noreferrer">
                      {source.label}
                    </a>
                    {source.date && ` (${formatSourceDate(source.date)})`}
                  </span>
                ))}
              </span>
            )}
          </div>
        ))}
        <small>Altitudes marked “about” are rounded: sources differ by a few metres. Check conditions locally before going high.</small>
      </div>
    </section>
  )
}
