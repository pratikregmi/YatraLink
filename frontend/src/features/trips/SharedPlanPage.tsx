import { useEffect, useState, type ReactNode } from 'react'

import { getApiErrorMessage, getApiErrorStatus } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { isNetworkError } from '../../lib/offline'
import { TouristShell } from '../explore/TouristShell'
import { copySharedPlan, dayDate, formatPlanDate, getSharedPlan, itemPath, itemPhoto, KIND_ICON, KIND_LABEL, saveCopyNotice, type SharedPlan, type SharedPlanItem } from './api'
import './trips.css'

type SharedPlanPageProps = {
  token: string
  navigate: (path: string) => void
  onRequireLogin: () => void
}

/** Keep shared plans out of search engines while the page is open. */
function useNoIndex() {
  useEffect(() => {
    const meta = document.createElement('meta')
    meta.name = 'robots'
    meta.content = 'noindex'
    document.head.appendChild(meta)
    return () => meta.remove()
  }, [])
}

function SharedItem({ item, navigate }: { item: SharedPlanItem; navigate: (path: string) => void }) {
  const photo = itemPhoto(item)
  const path = itemPath(item)
  const isNote = item.kind === 'note'
  const title = isNote ? item.note : item.target?.title ?? 'No longer listed'
  return (
    <li className={`plan-item plan-item--${item.kind}${item.available ? '' : ' plan-item--gone'}`}>
      <span className="plan-item-thumb" aria-hidden="true">
        {photo ? <img src={photo.src} alt="" loading="lazy" decoding="async" /> : KIND_ICON[item.kind]}
      </span>
      <div className="plan-item-body">
        <span className="plan-item-kind">{KIND_LABEL[item.kind]}</span>
        {isNote ? (
          <p className="plan-item-note-text">{title}</p>
        ) : path && item.available ? (
          <button type="button" className="plan-item-title" onClick={() => navigate(path)}>{title}</button>
        ) : (
          <span className="plan-item-title">{title}</span>
        )}
        {!isNote && item.target?.subtitle && <span className="plan-item-subtitle">{item.target.subtitle}</span>}
        {!item.available && <span className="plan-item-subtitle">This listing isn’t on YatraOne any more.</span>}
        {!isNote && item.note && <p className="plan-item-note">“{item.note}”</p>}
      </div>
    </li>
  )
}

export function SharedPlanPage({ token, navigate, onRequireLogin }: SharedPlanPageProps) {
  const { user } = useAuth()
  const [plan, setPlan] = useState<SharedPlan | null>(null)
  const [missing, setMissing] = useState(false)
  const [error, setError] = useState('')
  const [copying, setCopying] = useState(false)
  const [copyError, setCopyError] = useState('')
  useNoIndex()

  useEffect(() => {
    let active = true
    getSharedPlan(token)
      .then((data) => {
        if (!active) return
        setPlan(data)
        document.title = `${data.title} · Shared trip plan · YatraOne`
      })
      .catch((loadError) => {
        if (!active) return
        if (getApiErrorStatus(loadError) === 404) setMissing(true)
        else setError(isNetworkError(loadError) ? 'You’re offline. Open this link again when you’re connected.' : getApiErrorMessage(loadError, 'Could not load this plan.'))
      })
    return () => {
      active = false
    }
  }, [token])

  const planYourOwn = (
    <aside className="shared-plan-cta">
      <div>
        <strong>Plan your own Nepal trip</strong>
        <p>Save places, stays, guides and rentals to a day-by-day plan, see the permits you need, and share it the same way.</p>
      </div>
      <button type="button" className="tourist-primary" onClick={() => navigate(user?.role === 'TOURIST' ? '/trips' : '/explore')}>
        {user?.role === 'TOURIST' ? 'Go to my trips' : 'Start exploring'}
      </button>
    </aside>
  )

  const shell = (children: ReactNode) => (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin}>
      <section className="plan-page shared-plan">{children}</section>
    </TouristShell>
  )

  if (missing) {
    return shell(
      <>
        <div className="explore-empty">
          <strong>This shared plan isn’t available.</strong>
          <p>The traveler who shared it may have turned the link off or made a new one. Ask them for the current link.</p>
        </div>
        {planYourOwn}
      </>,
    )
  }

  if (!plan) {
    return shell(
      <>
        {error && <p className="explore-error" role="alert">{error}</p>}
        {!error && <div className="explore-skeleton-grid">{[0, 1, 2].map((key) => <span key={key} />)}</div>}
      </>,
    )
  }

  const copyPlan = () => {
    if (!user) {
      onRequireLogin()
      return
    }
    setCopying(true)
    setCopyError('')
    copySharedPlan(token)
      .then(({ plan: mine, skipped }) => {
        saveCopyNotice({ planId: mine.id, from: plan.owner_first_name, skipped, datesDropped: Boolean(plan.start_date && !mine.start_date) })
        navigate(`/trips/plans/${mine.id}`)
      })
      .catch((copyFailure) => {
        setCopyError(
          isNetworkError(copyFailure)
            ? 'You’re offline. Copy this plan when you’re connected.'
            : getApiErrorMessage(copyFailure, 'Could not copy this plan.'),
        )
        setCopying(false)
      })
  }

  const days = Array.from({ length: plan.day_count }, (_, index) => index + 1)
  const ideas = plan.items.filter((item) => item.day === null)
  const list = (items: SharedPlanItem[]) => (
    <ol className="plan-items">
      {items.map((item, index) => (
        <SharedItem key={`${item.kind}-${item.ref}-${item.day}-${index}`} item={item} navigate={navigate} />
      ))}
    </ol>
  )

  return shell(
    <>
      <header className="plan-header">
        <div className="plan-header-main">
          <span className="explore-eyebrow">Shared trip plan · read only</span>
          <h1 className="plan-title">{plan.title}</h1>
          <span className="plan-header-meta">
            Planned by {plan.owner_first_name}
            {' · '}
            {plan.start_date
              ? `${formatPlanDate(plan.start_date, true)} – ${formatPlanDate(dayDate(plan, plan.day_count) ?? plan.start_date, true)}`
              : `${plan.day_count} day${plan.day_count === 1 ? '' : 's'}, no dates yet`}
          </span>
        </div>
        <div className="shared-plan-copy">
          <button type="button" className="tourist-primary" onClick={copyPlan} disabled={copying} aria-describedby="shared-copy-hint">
            {copying ? 'Copying…' : user ? 'Copy to my trips' : 'Log in to copy'}
          </button>
          <span id="shared-copy-hint">
            {user ? 'Get your own plan to change. Theirs stays as it is.' : 'Get your own copy to change. Theirs stays as it is.'}
          </span>
        </div>
      </header>

      {copyError && <p className="explore-error" role="alert">{copyError}</p>}

      <div className="plan-layout">
        <div className="plan-days">
          {days.map((day) => {
            const items = plan.items.filter((item) => item.day === day)
            const date = dayDate(plan, day)
            return (
              <section className="plan-day" key={day} aria-labelledby={`shared-day-${day}`}>
                <h2 id={`shared-day-${day}`}>
                  Day {day}
                  {date && <small>{formatPlanDate(date, true)}</small>}
                </h2>
                {items.length > 0 ? list(items) : <p className="plan-day-empty">Nothing planned for this day yet.</p>}
              </section>
            )
          })}
        </div>

        <aside className="plan-side">
          {ideas.length > 0 && (
            <section className="plan-ideas" aria-labelledby="shared-ideas-title">
              <h2 id="shared-ideas-title">Ideas <small>{ideas.length}</small></h2>
              <p>Saved, not on a day yet.</p>
              {list(ideas)}
            </section>
          )}
          {plan.notes && (
            <section className="plan-notes" aria-labelledby="shared-notes-title">
              <h2 id="shared-notes-title">Trip notes</h2>
              <p className="shared-plan-notes">{plan.notes}</p>
            </section>
          )}
          {planYourOwn}
        </aside>
      </div>
    </>,
  )
}
