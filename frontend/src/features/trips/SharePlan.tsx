import { useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { newShareLink, sharePlan, shareUrl, stopSharingPlan, type Plan } from './api'

type SharePlanProps = {
  plan: Plan
  disabled: boolean
  onChange: (plan: Plan) => void
  onClose: () => void
}

/** Turn a read-only link to the plan on or off. */
export function SharePlan({ plan, disabled, onChange, onClose }: SharePlanProps) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)
  const token = plan.share_token
  const url = token ? shareUrl(token) : ''
  const canShareNatively = typeof navigator !== 'undefined' && typeof navigator.share === 'function'

  const run = async (action: () => Promise<Plan>, failure: string) => {
    setBusy(true)
    setError('')
    setCopied(false)
    try {
      onChange(await action())
    } catch (actionError) {
      setError(getApiErrorMessage(actionError, failure))
    } finally {
      setBusy(false)
    }
  }

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(url)
      setCopied(true)
    } catch {
      // Clipboard blocked: select the link so it can be copied by hand.
      const input = document.getElementById('plan-share-url') as HTMLInputElement | null
      input?.select()
      setError('Couldn’t copy automatically. The link is selected: copy it with your keyboard.')
    }
  }

  const shareNatively = () => {
    navigator.share({ title: plan.title, text: `My Nepal trip plan: ${plan.title}`, url }).catch(() => undefined)
  }

  const newLink = () => {
    if (window.confirm('Make a new link? The current link will stop working for anyone you sent it to.')) {
      void run(() => newShareLink(plan.id), 'Could not make a new link.')
    }
  }

  const stop = () => {
    if (window.confirm('Stop sharing? The link will stop working straight away.')) {
      void run(() => stopSharingPlan(plan.id), 'Could not turn the link off.')
    }
  }

  const locked = busy || disabled

  return (
    <section className="plan-share" aria-labelledby="plan-share-title">
      <header>
        <h2 id="plan-share-title">{token ? '🔗 Sharing is on' : '🔗 Share this plan'}</h2>
        <button type="button" className="plan-share-close" aria-label="Close sharing" onClick={onClose}>
          ×
        </button>
      </header>
      <p>
        Anyone with the link can see this plan’s days, places, notes and trip notes, without an account. They can’t change anything. Your
        bookings, messages and account details are never shown.
      </p>

      {token ? (
        <>
          <div className="plan-share-link">
            <input id="plan-share-url" readOnly value={url} aria-label="Share link" onFocus={(event) => event.currentTarget.select()} />
            <button type="button" className="tourist-primary" disabled={locked} onClick={() => void copy()}>
              {copied ? '✓ Copied' : 'Copy link'}
            </button>
            {canShareNatively && (
              <button type="button" className="tourist-secondary" disabled={locked} onClick={shareNatively}>
                Share…
              </button>
            )}
          </div>
          <div className="plan-share-actions">
            <button type="button" className="tourist-link-button" disabled={locked} onClick={newLink}>
              Make a new link
            </button>
            <button type="button" className="tourist-link-button tourist-link-button--danger" disabled={locked} onClick={stop}>
              Stop sharing
            </button>
          </div>
        </>
      ) : (
        <button type="button" className="tourist-primary" disabled={locked} onClick={() => void run(() => sharePlan(plan.id), 'Could not create a link.')}>
          {busy ? 'Creating link…' : 'Create a share link'}
        </button>
      )}
      {disabled && <small>Sharing needs a connection.</small>}
      {error && <p className="explore-error" role="alert">{error}</p>}
    </section>
  )
}
