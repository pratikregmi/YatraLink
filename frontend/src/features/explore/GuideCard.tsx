import type { Guide } from './api'
import { CATEGORY_LABELS, TRUST_LABELS, formatRate, initials } from './labels'

type GuideCardProps = {
  guide: Guide
  highlightLanguage?: string
  onOpen: () => void
}

export function RatingSummary({ guide }: { guide: Pick<Guide, 'review_count' | 'average_rating'> }) {
  if (guide.review_count === 0 || guide.average_rating === null) {
    return <span className="rating-summary rating-summary--empty">No reviews yet</span>
  }
  return (
    <span className="rating-summary">
      <span aria-hidden="true">★</span> {guide.average_rating.toFixed(1)}
      <span className="rating-count">
        · {guide.review_count} review{guide.review_count === 1 ? '' : 's'}
      </span>
    </span>
  )
}

export function TrustBadge({ level }: { level: Guide['trust_level'] }) {
  const trust = TRUST_LABELS[level] ?? TRUST_LABELS.unverified
  return (
    <span className={`trust-badge trust-badge--${level}`} title={trust.detail}>
      {level === 'unverified' ? '○' : '✓'} {trust.label}
    </span>
  )
}

export function GuideCard({ guide, highlightLanguage, onOpen }: GuideCardProps) {
  const rate = formatRate(guide.daily_rate)
  return (
    <article className="guide-card">
      <div className="guide-card-top">
        <span className="guide-card-avatar" aria-hidden="true">{initials(guide.full_name)}</span>
        <div className="guide-card-heading">
          <h3>{guide.full_name || 'YatraLink guide'}</h3>
          <span>
            {CATEGORY_LABELS[guide.category]} · {guide.years_experience} yr{guide.years_experience === 1 ? '' : 's'} experience
          </span>
        </div>
      </div>

      <p className="guide-card-bio">{guide.bio}</p>

      <div className="guide-card-languages" aria-label="Languages spoken">
        {guide.languages.length === 0 && <span className="language-chip language-chip--muted">Languages not listed</span>}
        {guide.languages.map((language) => (
          <span
            key={language}
            className={`language-chip${highlightLanguage && language.toLowerCase() === highlightLanguage.toLowerCase() ? ' language-chip--match' : ''}`}
          >
            {language}
          </span>
        ))}
      </div>

      <div className="guide-card-meta">
        <RatingSummary guide={guide} />
        <TrustBadge level={guide.trust_level} />
      </div>

      <div className="guide-card-footer">
        <span className="guide-card-rate">
          {rate ? (
            <>
              <strong>{rate}</strong> / day
            </>
          ) : (
            'Rate on request'
          )}
        </span>
        <button type="button" className="tourist-primary" onClick={onOpen}>
          View profile
        </button>
      </div>
    </article>
  )
}
