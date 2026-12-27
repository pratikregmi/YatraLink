import { useState, type FormEvent } from 'react'

import { passwordRules, isStrongPassword } from '../components/auth/passwordRules'
import '../components/auth/AuthVerification.css'
import { confirmPasswordReset, getApiErrorMessage, requestPasswordReset } from '../lib/api'
import { isNetworkError } from '../lib/offline'

type ResetPasswordPageProps = {
  navigate: (path: string) => void
}

function errorText(error: unknown, fallback: string) {
  return isNetworkError(error) ? 'You’re offline. Try again when you’re connected.' : getApiErrorMessage(error, fallback)
}

/** Step 1: ask for a link. The answer is the same whether or not the account exists. */
function RequestLink({ heading, intro }: { heading: string; intro: string }) {
  const [email, setEmail] = useState(() => new URLSearchParams(window.location.search).get('email') ?? '')
  const [sending, setSending] = useState(false)
  const [sentTo, setSentTo] = useState('')
  const [error, setError] = useState('')

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const address = email.trim()
    if (!/^\S+@\S+\.\S+$/.test(address)) {
      setError('Enter the email address you signed up with.')
      return
    }
    setSending(true)
    setError('')
    requestPasswordReset(address)
      .then(() => setSentTo(address))
      .catch((requestError) => setError(errorText(requestError, 'Could not send the link. Try again in a moment.')))
      .finally(() => setSending(false))
  }

  if (sentTo) {
    return (
      <>
        <span className="verify-icon verify-icon--success" aria-hidden="true">✉</span>
        <span className="verify-kicker">CHECK YOUR EMAIL</span>
        <h1>Look for a reset link</h1>
        <p>
          If <strong>{sentTo}</strong> has a YatraOne account, we’ve sent it a link to choose a new password. The link works once and
          only for a short time, so use it soon. Check your spam folder if it doesn’t arrive.
        </p>
        <button type="button" className="verify-secondary-button" onClick={() => setSentTo('')}>
          Use a different email
        </button>
      </>
    )
  }

  return (
    <>
      <span className="verify-kicker">RESET PASSWORD</span>
      <h1>{heading}</h1>
      <p>{intro}</p>
      <form className="verify-resend-form" onSubmit={submit} noValidate>
        <label className="verify-resend-label" htmlFor="reset-email">Email address</label>
        <div className="verify-resend-row">
          <input
            id="reset-email"
            type="email"
            autoComplete="email"
            placeholder="you@example.com"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            required
          />
          <button type="submit" className="verify-secondary-button" disabled={sending || !email.trim()}>
            {sending ? 'Sending…' : 'Send link'}
          </button>
        </div>
        {error && <p className="reset-error" role="alert">{error}</p>}
      </form>
    </>
  )
}

/** Step 2: from the emailed link, choose the new password. */
function ChoosePassword({ token, navigate, onExpired }: { token: string; navigate: (path: string) => void; onExpired: () => void }) {
  const [password, setPassword] = useState('')
  const [confirmation, setConfirmation] = useState('')
  const [visible, setVisible] = useState(false)
  const [saving, setSaving] = useState(false)
  const [done, setDone] = useState(false)
  const [error, setError] = useState('')
  const matches = confirmation.length > 0 && password === confirmation

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!isStrongPassword(password)) {
      setError('Your new password needs every item on the list above.')
      return
    }
    if (password !== confirmation) {
      setError('The two passwords don’t match.')
      return
    }
    setSaving(true)
    setError('')
    confirmPasswordReset(token, password, confirmation)
      .then(() => setDone(true))
      .catch((saveError) => {
        const message = errorText(saveError, 'Could not change your password.')
        if (/invalid or expired/i.test(message)) onExpired()
        else setError(message)
      })
      .finally(() => setSaving(false))
  }

  if (done) {
    return (
      <>
        <span className="verify-icon verify-icon--success" aria-hidden="true">✓</span>
        <span className="verify-kicker">PASSWORD CHANGED</span>
        <h1>You’re all set</h1>
        <p>Your new password is saved, and you’ve been signed out on every device. Log in with the new password.</p>
        <button type="button" className="verify-primary-button" onClick={() => navigate('/login')}>
          Go to log in <span aria-hidden="true">→</span>
        </button>
      </>
    )
  }

  return (
    <>
      <span className="verify-kicker">RESET PASSWORD</span>
      <h1>Choose a new password</h1>
      <p>Pick something you don’t use anywhere else.</p>
      <form className="reset-password-form" onSubmit={submit} noValidate>
        <label className="reset-field">
          <span>New password</span>
          <div className="reset-password-input">
            <input
              id="reset-password"
              type={visible ? 'text' : 'password'}
              autoComplete="new-password"
              value={password}
              onChange={(event) => {
                setPassword(event.target.value)
                setError('')
              }}
              aria-describedby="reset-password-rules"
              required
            />
            <button
              type="button"
              className="auth-text-button"
              onClick={() => setVisible((value) => !value)}
              aria-label={visible ? 'Hide password' : 'Show password'}
              aria-pressed={visible}
            >
              {visible ? 'Hide' : 'Show'}
            </button>
          </div>
        </label>
        <ul id="reset-password-rules" className="auth-password-rules" aria-label="Password requirements">
          {passwordRules.map((rule) => {
            const met = rule.test(password)
            return (
              <li key={rule.key} className={met ? 'auth-password-rule auth-password-rule--met' : 'auth-password-rule'}>
                <span className="auth-password-rule-mark" aria-hidden="true">{met ? '✓' : ''}</span>
                {rule.label}
                <span className="auth-visually-hidden">{met ? ' (done)' : ' (missing)'}</span>
              </li>
            )
          })}
        </ul>
        <label className="reset-field">
          <span>Type it again</span>
          <input
            id="reset-password-confirm"
            type={visible ? 'text' : 'password'}
            autoComplete="new-password"
            value={confirmation}
            onChange={(event) => {
              setConfirmation(event.target.value)
              setError('')
            }}
            required
          />
          {confirmation && !matches && <span className="reset-error">The passwords don’t match yet.</span>}
        </label>
        {error && <p className="reset-error" role="alert">{error}</p>}
        <button type="submit" className="verify-primary-button" disabled={saving}>
          {saving ? 'Saving…' : 'Save new password'}
        </button>
      </form>
    </>
  )
}

export function ResetPasswordPage({ navigate }: ResetPasswordPageProps) {
  const [token] = useState(() => new URLSearchParams(window.location.search).get('token')?.trim() ?? '')
  const [expired, setExpired] = useState(false)

  return (
    <div className="verify-shell">
      <a className="verify-brand" href="/" onClick={(event) => { event.preventDefault(); navigate('/') }}>
        YatraOne
      </a>
      <main className="verify-card" aria-live="polite">
        {token && !expired ? (
          <ChoosePassword token={token} navigate={navigate} onExpired={() => setExpired(true)} />
        ) : (
          <RequestLink
            heading={expired ? 'This reset link has expired or was used' : 'Forgot your password?'}
            intro={
              expired
                ? 'Reset links work once, for a short time, and stop working when a newer one is sent. Enter your email to get a fresh link.'
                : 'Enter the email you signed up with and we’ll send you a link to choose a new one.'
            }
          />
        )}
      </main>
    </div>
  )
}
