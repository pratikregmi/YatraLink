import type { Phone } from './api'

/** A phone number that dials when tapped. */
export function PhoneLink({ phone, compact = false }: { phone: Phone; compact?: boolean }) {
  return (
    <a className={`safety-phone${compact ? ' safety-phone--compact' : ''}`} href={`tel:${phone.tel}`}>
      <span className="safety-phone-label">{phone.label}</span>
      <strong>{phone.number}</strong>
      {!compact && phone.note && <small>{phone.note}</small>}
    </a>
  )
}

export function SourceLine({ sources, label = 'Sources' }: { sources: { label: string; url: string }[]; label?: string }) {
  return (
    <p className="travel-source-line">
      {label}:{' '}
      {sources.map((source, index) => (
        <span key={source.url}>
          {index > 0 && ' · '}
          <a href={source.url} target="_blank" rel="noopener noreferrer">{source.label}</a>
        </span>
      ))}
    </p>
  )
}
