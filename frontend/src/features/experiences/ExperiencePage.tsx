import { useEffect, useRef, useState, type FormEvent } from 'react'

import { getApiErrorMessage, getApiErrorStatus } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { TrustBadge } from '../explore/GuideCard'
import { formatDay } from '../explore/labels'
import { TouristShell } from '../explore/TouristShell'
import { MessageButton } from '../messages/MessageButton'
import { formatRupees } from '../rentals/api'
import {
  CATEGORY_MARK,
  describeWeekdays,
  formatDuration,
  getExperience,
  getPlaces,
  localIsoDay,
  nextRunDays,
  requestExperience,
  weekdayOf,
  WEEKDAY_NAMES,
  type DayPlaces,
  type Experience,
  type ExperienceBooking,
} from './api'
import '../explore/explore-guide.css'
import './experiences.css'

type ExperiencePageProps = {
  id: number
  navigate: (path: string) => void
  onRequireLogin: () => void
}

function shortDay(iso: string) {
  const [year, month, day] = iso.split('-').map(Number)
  return new Date(year, month - 1, day).toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short' })
}

function BookingCard({ item, onRequireLogin, navigate }: { item: Experience; onRequireLogin: () => void; navigate: (path: string) => void }) {
  const { user } = useAuth()
  const [quickDays] = useState(() => nextRunDays(item.weekdays))
  const [day, setDay] = useState(quickDays[0] ?? '')
  const [places, setPlaces] = useState<DayPlaces | null>(null)
  const [people, setPeople] = useState(1)
  const [notes, setNotes] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const [sent, setSent] = useState<ExperienceBooking | null>(null)
  // Blocks a second submit before React has re-rendered the disabled button.
  const sending = useRef(false)
  const isTraveler = user?.role === 'TOURIST'
  const runsThatDay = day !== '' && item.weekdays.includes(weekdayOf(day))

  useEffect(() => {
    if (!runsThatDay) return
    let active = true
    getPlaces(item.id, day)
      .then((data) => active && setPlaces(data))
      .catch(() => active && setPlaces(null))
    return () => {
      active = false
    }
  }, [item.id, day, runsThatDay])

  // Places are only meaningful for the day they were fetched for.
  const placesNow = places && places.day === day && runsThatDay ? places : null
  const most = Math.max(1, Math.min(item.max_group, placesNow?.places_left ?? item.max_group))
  const count = Math.min(people, most)
  const full = placesNow !== null && placesNow.places_left === 0

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (sending.current) return
    if (!user) {
      onRequireLogin()
      return
    }
    if (!runsThatDay) {
      setError(`This experience runs ${describeWeekdays(item.weekdays).toLowerCase()}. Pick one of those days.`)
      return
    }
    sending.current = true
    setSaving(true)
    setError('')
    try {
      setSent(await requestExperience({ experience_id: item.id, day, people: count, notes: notes.trim() || null }))
    } catch (sendError) {
      setError(getApiErrorMessage(sendError, 'Could not send your request.'))
      getPlaces(item.id, day).then(setPlaces).catch(() => undefined)
    } finally {
      sending.current = false
      setSaving(false)
    }
  }

  if (sent) {
    return (
      <aside className="xp-book xp-book--sent" aria-live="polite">
        <span className="xp-book-stamp">Request sent</span>
        <h2>{item.guide.name.split(' ')[0]} will confirm soon.</h2>
        <p>
          {formatDay(sent.day)} · {sent.people} {sent.people === 1 ? 'person' : 'people'} · {formatRupees(sent.price_snapshot)}
        </p>
        <p className="xp-book-small">We’ll email you when the guide accepts or declines. Nothing is paid now.</p>
        <button type="button" className="xp-cta" onClick={() => navigate('/trips')}>
          See it in My trips
        </button>
      </aside>
    )
  }

  return (
    <aside className="xp-book" aria-labelledby="xp-book-title">
      <div className="xp-book-price">
        <strong id="xp-book-title">{formatRupees(item.price_per_person)}</strong> per person
      </div>
      <form onSubmit={(event) => void submit(event)}>
        <fieldset className="xp-book-days">
          <legend>Choose a day</legend>
          <div>
            {quickDays.map((iso) => (
              <button type="button" key={iso} className={day === iso ? 'is-on' : ''} aria-pressed={day === iso} onClick={() => setDay(iso)}>
                {shortDay(iso)}
              </button>
            ))}
          </div>
          <label className="xp-book-other">
            <span>or another date</span>
            <input type="date" min={localIsoDay(0)} max={localIsoDay(730)} value={day} onChange={(event) => setDay(event.target.value)} />
          </label>
          {day && !runsThatDay && (
            <small className="xp-book-warn">
              Not on {WEEKDAY_NAMES[weekdayOf(day)]}s. It runs {describeWeekdays(item.weekdays).toLowerCase()}.
            </small>
          )}
          {placesNow && (
            <small className={full ? 'xp-book-warn' : 'xp-book-ok'}>
              {full ? 'Full on this day. Try another.' : `${placesNow.places_left} of ${item.max_group} places left`}
            </small>
          )}
        </fieldset>

        <div className="xp-book-people">
          <span id="xp-people-label">People</span>
          <div role="group" aria-labelledby="xp-people-label">
            <button type="button" aria-label="One fewer" disabled={count <= 1} onClick={() => setPeople(Math.max(1, count - 1))}>
              −
            </button>
            <output aria-live="polite">{count}</output>
            <button type="button" aria-label="One more" disabled={count >= most} onClick={() => setPeople(Math.min(most, count + 1))}>
              +
            </button>
          </div>
        </div>

        <label className="xp-book-notes">
          <span>Message for the guide (optional)</span>
          <textarea rows={2} maxLength={1000} value={notes} onChange={(event) => setNotes(event.target.value)} placeholder="Food allergies, mobility, questions…" />
        </label>

        <div className="xp-book-total">
          <span>Total</span>
          <strong>{formatRupees(Number(item.price_per_person) * count)}</strong>
        </div>

        {error && (
          <p className="explore-error" role="alert">
            {error}
          </p>
        )}

        {user && !isTraveler ? (
          <p className="xp-book-small">Experiences are booked from traveler accounts.</p>
        ) : (
          <button type="submit" className="xp-cta xp-cta--block" disabled={saving || full}>
            {saving ? 'Sending…' : user ? 'Request to join' : 'Log in to request'}
          </button>
        )}
        <p className="xp-book-small">The guide confirms or declines. Nothing is paid now; you pay {item.guide.name.split(' ')[0]} on the day.</p>
      </form>
    </aside>
  )
}

export function ExperiencePage({ id, navigate, onRequireLogin }: ExperiencePageProps) {
  const [item, setItem] = useState<Experience | null>(null)
  const [missing, setMissing] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    getExperience(id)
      .then((data) => {
        if (!active) return
        setItem(data)
        document.title = `${data.title} · YatraOne`
      })
      .catch((loadError) => {
        if (!active) return
        if (getApiErrorStatus(loadError) === 404) setMissing(true)
        else setError(getApiErrorMessage(loadError, 'Could not load this experience.'))
      })
    return () => {
      active = false
    }
  }, [id])

  const paragraphs = item?.description.split(/\n\s*\n/).map((part) => part.trim()).filter(Boolean) ?? []
  const included = item?.includes?.split(/[,\n]/).map((part) => part.trim()).filter(Boolean) ?? []

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="experiences" tone="paper">
      <div className="guidebook xp">
        <nav className="xp-crumbs" aria-label="Breadcrumb">
          <button type="button" onClick={() => navigate('/experiences')}>
            ← All experiences
          </button>
        </nav>

        {missing && (
          <div className="xp-blank">
            <div>
              <h2>This experience isn’t available.</h2>
              <p>The guide may have paused it, or it’s being updated.</p>
              <button type="button" className="xp-cta" onClick={() => navigate('/experiences')}>
                See other experiences
              </button>
            </div>
          </div>
        )}
        {error && (
          <p className="explore-error" role="alert">
            {error}
          </p>
        )}
        {!item && !missing && !error && <div className="xp-ticket xp-ticket--ghost" aria-hidden="true" />}

        {item && (
          <div className="xp-detail">
            <article className="xp-detail-main">
              <span className="xp-ticket-kind">
                <span aria-hidden="true">{CATEGORY_MARK[item.category]}</span> {item.category_label} · {item.destination.name}
              </span>
              <h1>{item.title}</h1>
              <p className="xp-lede">{item.summary}</p>

              <dl className="xp-facts">
                <div>
                  <dt>How long</dt>
                  <dd>{formatDuration(item.duration_minutes)}</dd>
                </div>
                <div>
                  <dt>Runs</dt>
                  <dd>
                    {describeWeekdays(item.weekdays)}
                    {item.start_time ? `, ${item.start_time}` : ''}
                  </dd>
                </div>
                <div>
                  <dt>Group</dt>
                  <dd>Up to {item.max_group}</dd>
                </div>
                <div>
                  <dt>Meet at</dt>
                  <dd>{item.meeting_point}</dd>
                </div>
              </dl>

              <h2 className="xp-h2">What you’ll do</h2>
              {paragraphs.map((text, index) => (
                <p key={index} className="xp-body">
                  {text}
                </p>
              ))}

              {included.length > 0 && (
                <>
                  <h2 className="xp-h2">Included</h2>
                  <ul className="xp-included">
                    {included.map((text) => (
                      <li key={text}>{text}</li>
                    ))}
                  </ul>
                </>
              )}

              <section className="xp-host" aria-label="Your guide">
                <div>
                  <span className="xp-host-label">Your guide</span>
                  <button type="button" className="xp-host-name" onClick={() => navigate(`/guides/${item.guide.provider_id}`)}>
                    {item.guide.name}
                  </button>
                  {item.guide.languages.length > 0 && <small>Speaks {item.guide.languages.join(', ')}</small>}
                </div>
                <TrustBadge level={item.trust_level} />
                <MessageButton
                  providerId={item.guide.provider_id}
                  name={item.guide.name}
                  about={item.title}
                  placeholder="Ask about the day, the group or anything else before you request."
                  variant="small"
                />
              </section>
            </article>

            <BookingCard key={item.id} item={item} onRequireLogin={onRequireLogin} navigate={navigate} />
          </div>
        )}
      </div>
    </TouristShell>
  )
}
