import { useEffect, useState, type FormEvent } from 'react'

import { getApiErrorMessage, type ProviderCategory } from '../../lib/api'
import { listDestinations, listLanguages, type DestinationSummary, type Guide } from '../explore/api'
import { CATEGORY_LABELS } from '../explore/labels'
import { updateMyGuideProfile } from './api'

type GuideProfileFormProps = {
  profile: Guide
  onSaved: (profile: Guide) => void
}

export function GuideProfileForm({ profile, onSaved }: GuideProfileFormProps) {
  const [category, setCategory] = useState<ProviderCategory>(profile.category)
  const [bio, setBio] = useState(profile.bio)
  const [years, setYears] = useState(String(profile.years_experience))
  const [rate, setRate] = useState(profile.daily_rate ?? '')
  const [languages, setLanguages] = useState(profile.languages)
  const [destinations, setDestinations] = useState(profile.destinations)
  const [languageOptions, setLanguageOptions] = useState<string[]>([])
  const [destinationOptions, setDestinationOptions] = useState<DestinationSummary[]>([])
  const [error, setError] = useState('')
  const [saved, setSaved] = useState(false)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    listLanguages().then(setLanguageOptions).catch(() => undefined)
    listDestinations().then(setDestinationOptions).catch(() => undefined)
  }, [])

  const toggle = (list: string[], value: string, setter: (next: string[]) => void) => {
    setter(list.includes(value) ? list.filter((item) => item !== value) : [...list, value])
    setSaved(false)
  }

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault()
    const yearsNumber = Number(years)
    if (bio.trim().length < 20) return setError('Your bio needs at least 20 characters.')
    if (!Number.isInteger(yearsNumber) || yearsNumber < 0 || yearsNumber > 80) return setError('Years of experience must be a whole number from 0 to 80.')
    if (rate && Number(rate) < 0) return setError('Daily rate cannot be negative.')
    if (languages.length === 0) return setError('Choose at least one language.')
    if (destinations.length === 0) return setError('Choose at least one place you cover.')
    setSaving(true)
    setError('')
    try {
      const updated = await updateMyGuideProfile({
        category,
        bio: bio.trim(),
        years_experience: yearsNumber,
        daily_rate: rate === '' ? null : rate,
        languages,
        destinations,
      })
      onSaved(updated)
      setSaved(true)
    } catch (saveError) {
      setError(getApiErrorMessage(saveError, 'Could not save your profile.'))
    } finally {
      setSaving(false)
    }
  }

  return (
    <form className="dashboard-panel dashboard-form" onSubmit={(event) => void handleSubmit(event)}>
      <div className="dashboard-form-grid">
        <label>
          <span>Service</span>
          <select value={category} onChange={(event) => setCategory(event.target.value as ProviderCategory)}>
            {Object.entries(CATEGORY_LABELS).map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
        </label>
        <label>
          <span>Years of experience</span>
          <input type="number" min={0} max={80} value={years} onChange={(event) => setYears(event.target.value)} />
        </label>
        <label>
          <span>Daily rate (USD)</span>
          <input type="number" min={0} max={99999999} step="0.01" value={rate} placeholder="Leave empty if you don’t take online requests" onChange={(event) => setRate(event.target.value)} />
        </label>
      </div>

      <label>
        <span>About you</span>
        <textarea rows={5} maxLength={2000} value={bio} onChange={(event) => setBio(event.target.value)} />
        <small>{bio.length}/2000</small>
      </label>

      <fieldset>
        <legend>Languages you guide in</legend>
        <div className="provider-chip-row">
          {languageOptions.map((language) => (
            <button
              type="button"
              key={language}
              aria-pressed={languages.includes(language)}
              className={languages.includes(language) ? 'provider-chip provider-chip--on' : 'provider-chip'}
              onClick={() => toggle(languages, language, setLanguages)}
            >
              {language}
            </button>
          ))}
        </div>
      </fieldset>

      <fieldset>
        <legend>Places you cover</legend>
        <div className="provider-chip-row">
          {destinationOptions.map((destination) => (
            <button
              type="button"
              key={destination.slug}
              aria-pressed={destinations.includes(destination.slug)}
              className={destinations.includes(destination.slug) ? 'provider-chip provider-chip--on' : 'provider-chip'}
              onClick={() => toggle(destinations, destination.slug, setDestinations)}
            >
              {destination.name}
            </button>
          ))}
        </div>
      </fieldset>

      {error && <p className="explore-error" role="alert">{error}</p>}
      {saved && <p className="dashboard-success" role="status">✓ Profile saved</p>}
      <div>
        <button type="submit" className="tourist-primary" disabled={saving}>{saving ? 'Saving…' : 'Save profile'}</button>
      </div>
    </form>
  )
}
