import { MONTHS, type MonthInfo } from './api'

/** Twelve months, marking the popular ones and the monsoon. */
export function MonthStrip({ months }: { months: MonthInfo[] }) {
  return (
    <div className="month-strip-wrap">
      <ol className="month-strip" aria-label="Months of the year">
        {months.map((info) => {
          const state = [info.popular ? 'popular' : '', info.monsoon ? (info.dry_in_monsoon ? 'monsoon, mostly dry here' : 'monsoon') : '']
            .filter(Boolean)
            .join(', ')
          return (
            <li
              key={info.month}
              className={[
                'month',
                info.popular && 'month--popular',
                info.monsoon && !info.dry_in_monsoon && 'month--monsoon',
                info.dry_in_monsoon && 'month--dry',
              ]
                .filter(Boolean)
                .join(' ')}
              aria-label={`${MONTHS[info.month - 1]}${state ? `: ${state}` : ''}`}
            >
              <span>{MONTHS[info.month - 1]}</span>
              <small aria-hidden="true">{info.monsoon ? (info.dry_in_monsoon ? '☀️' : '🌧️') : info.popular ? '★' : ''}</small>
            </li>
          )
        })}
      </ol>
      <ul className="month-legend">
        <li><span className="month-dot month-dot--popular" aria-hidden="true" /> Popular months</li>
        {months.some((info) => info.monsoon && !info.dry_in_monsoon) && <li><span aria-hidden="true">🌧️</span> Monsoon (June to September)</li>}
        {months.some((info) => info.dry_in_monsoon) && <li><span aria-hidden="true">☀️</span> Monsoon, but mostly dry here</li>}
      </ul>
    </div>
  )
}
