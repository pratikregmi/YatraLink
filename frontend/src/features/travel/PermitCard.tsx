import { KIND_ICON, type Permit } from './api'

type PermitCardProps = {
  permit: Permit
  /** Show which destinations need it (on the all-permits page). */
  showPlaces?: boolean
  onOpenPlace?: (slug: string) => void
}

export function PermitCard({ permit, showPlaces = false, onOpenPlace }: PermitCardProps) {
  return (
    <article className={`permit-card permit-card--${permit.kind}`} id={`permit-${permit.slug}`}>
      <div className="permit-card-top">
        <span className="permit-card-icon" aria-hidden="true">{KIND_ICON[permit.kind]}</span>
        <div>
          <span className="permit-card-kind">{permit.kind_label}</span>
          <h3>{permit.name}</h3>
        </div>
      </div>
      <p className="permit-card-summary">{permit.summary}</p>

      {permit.fees.length > 0 && (
        <dl className="permit-fees">
          {permit.fees.map((fee) => (
            <div key={fee.who}>
              <dt>{fee.who}</dt>
              <dd>{fee.amount}</dd>
            </div>
          ))}
        </dl>
      )}
      {permit.fee_note && <p className="permit-card-note">{permit.fee_note}</p>}
      {permit.rules.length > 0 && (
        <ul className="permit-card-rules">
          {permit.rules.map((rule) => <li key={rule}>{rule}</li>)}
        </ul>
      )}
      <p className="permit-card-where"><strong>Where to get it:</strong> {permit.where}</p>

      {showPlaces && (
        <div className="permit-card-places" aria-label="Needed for">
          {permit.destinations.map((place) => (
            <button key={place.slug} type="button" onClick={() => onOpenPlace?.(place.slug)}>{place.name}</button>
          ))}
        </div>
      )}

      <details className="permit-card-sources">
        <summary>Sources ({permit.sources.length})</summary>
        <ul>
          {permit.sources.map((source) => (
            <li key={source.url}>
              <a href={source.url} target="_blank" rel="noopener noreferrer">{source.label} ↗</a>
            </li>
          ))}
        </ul>
      </details>
    </article>
  )
}
