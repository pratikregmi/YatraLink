import { useEffect, useState, type FormEvent } from 'react'

import { useResendVerification } from '../components/auth/useResendVerification'
import '../components/auth/AuthVerification.css'
import {
  getApiErrorMessage,
  getApiErrorStatus,
  verifyEmail,
  type EmailVerificationResult,
} from '../lib/api'

type VerifyEmailPageProps = {
  navigate: (path: string) => void
}

type VerifyState =
  | { status: 'verifying' }
  | { status: 'verified'; result: EmailVerificationResult }
  | { status: 'already-verified' }
  | { status: 'invalid'; message: string }
  | { status: 'missing' }

// Verification links are single use. React StrictMode runs effects twice in
// development, so remember the request per token instead of sending it twice.
const verificationRequests = new Map<string, Promise<EmailVerificationResult>>()

function verifyOnce(token: string) {
  let request = verificationRequests.get(token)
  if (!request) {
    request = verifyEmail(token)
    verificationRequests.set(token, request)
  }
  return request
}

function ResendForm() {
  const [email, setEmail] = useState('')
  const { resend, label, message, state, disabled } = useResendVerification()

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    void resend(email)
  }

  return (
    <form className="verify-resend-form" onSubmit={handleSubmit} noValidate>
      <label className="verify-resend-label" htmlFor="verify-resend-email">Get a new link</label>
      <div className="verify-resend-row">
        <input
          id="verify-resend-email"
          type="email"
          autoComplete="email"
          placeholder="you@example.com"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          required
        />
        <button type="submit" className="verify-secondary-button" disabled={disabled || !email.trim()}>
          {label}
        </button>
      </div>
      {message && (
        <p className={state === 'error' ? 'auth-inline-message auth-inline-message--error' : 'auth-inline-message'}>
          {message}
        </p>
      )}
    </form>
  )
}

export function VerifyEmailPage({ navigate }: VerifyEmailPageProps) {
  const [token] = useState(() => new URLSearchParams(window.location.search).get('token')?.trim() ?? '')
  const [state, setState] = useState<VerifyState>(() => (token ? { status: 'verifying' } : { status: 'missing' }))

  useEffect(() => {
    if (!token) {
      return
    }
    let active = true
    verifyOnce(token)
      .then((result) => {
        if (active) {
          setState({ status: 'verified', result })
        }
      })
      .catch((error: unknown) => {
        if (!active) {
          return
        }
        if (getApiErrorStatus(error) === 409) {
          setState({ status: 'already-verified' })
          return
        }
        setState({
          status: 'invalid',
          message: getApiErrorMessage(error, 'This verification link is not valid.'),
        })
      })
    return () => {
      active = false
    }
  }, [token])

  const goToLogin = (result?: EmailVerificationResult) => {
    if (!result) {
      navigate('/login')
      return
    }
    const role = result.role === 'LOCAL_GUIDE' ? 'guide' : result.role === 'BLOGGER' ? 'storyteller' : 'tourist'
    navigate(`/${role}/login?email=${encodeURIComponent(result.email)}`)
  }

  return (
    <div className="verify-shell">
      <a className="verify-brand" href="/" onClick={(event) => { event.preventDefault(); navigate('/') }}>
        YatraLink
      </a>

      <main className="verify-card" aria-live="polite">
        {state.status === 'verifying' && (
          <>
            <span className="verify-spinner" aria-hidden="true" />
            <h1>Confirming your email…</h1>
            <p>This only takes a moment.</p>
          </>
        )}

        {state.status === 'verified' && (
          <>
            <span className="verify-icon verify-icon--success" aria-hidden="true">✓</span>
            <span className="verify-kicker">EMAIL CONFIRMED</span>
            <h1>
              {state.result.role === 'LOCAL_GUIDE'
                ? `Welcome aboard, ${state.result.full_name.split(' ')[0]}`
                : `You're all set, ${state.result.full_name.split(' ')[0]}`}
            </h1>
            <p>
              <strong>{state.result.email}</strong> is confirmed.{' '}
              {state.result.role === 'LOCAL_GUIDE'
                ? 'Log in to complete your guide profile. Profiles are reviewed before travelers can see them.'
                : state.result.role === 'BLOGGER'
                  ? 'Log in to your storyteller account. You can publish once an admin approves you.'
                  : 'Log in to start discovering local guides and services across Nepal.'}
            </p>
            <button type="button" className="verify-primary-button" onClick={() => goToLogin(state.result)}>
              {state.result.role === 'LOCAL_GUIDE'
                ? 'Log in as Local Guide'
                : state.result.role === 'BLOGGER'
                  ? 'Log in as Storyteller'
                  : 'Log in to YatraLink'}
              <span aria-hidden="true">→</span>
            </button>
          </>
        )}

        {state.status === 'already-verified' && (
          <>
            <span className="verify-icon verify-icon--success" aria-hidden="true">✓</span>
            <span className="verify-kicker">ALREADY CONFIRMED</span>
            <h1>Your email is already verified</h1>
            <p>This link has already been used. You can log in with your email and password.</p>
            <button type="button" className="verify-primary-button" onClick={() => goToLogin()}>
              Go to log in <span aria-hidden="true">→</span>
            </button>
          </>
        )}

        {state.status === 'invalid' && (
          <>
            <span className="verify-icon verify-icon--error" aria-hidden="true">!</span>
            <span className="verify-kicker verify-kicker--error">LINK NOT VALID</span>
            <h1>This link has expired or was replaced</h1>
            <p>
              Verification links last 24 hours, work once, and stop working when a newer one is sent.
              Enter your email to get a fresh link.
            </p>
            <ResendForm />
          </>
        )}

        {state.status === 'missing' && (
          <>
            <span className="verify-icon verify-icon--error" aria-hidden="true">?</span>
            <span className="verify-kicker verify-kicker--error">LINK INCOMPLETE</span>
            <h1>We couldn’t read this link</h1>
            <p>Open the full link from your verification email, or request a new one below.</p>
            <ResendForm />
          </>
        )}
      </main>
    </div>
  )
}
