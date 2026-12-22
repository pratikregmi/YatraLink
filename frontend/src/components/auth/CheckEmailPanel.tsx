import type { AccountKind } from './accountKinds'
import { useResendVerification } from './useResendVerification'

type CheckEmailPanelProps = {
  email: string
  role: AccountKind
  onLogin: () => void
  onUseDifferentEmail: () => void
}

const steps = {
  tourist: [
    'Open the email from YatraLink',
    'Click “Confirm my email”',
    'Log in and start exploring Nepal',
  ],
  guide: [
    'Open the email from YatraLink',
    'Click “Confirm email and continue”',
    'Log in and complete your guide profile',
  ],
  storyteller: [
    'Open the email from YatraLink',
    'Click the confirmation link',
    'Log in. You can write once an admin approves your account',
  ],
}

export function CheckEmailPanel({ email, role, onLogin, onUseDifferentEmail }: CheckEmailPanelProps) {
  const { resend, label, message, state, disabled } = useResendVerification({ startInCooldown: true })
  const roleLabel = { tourist: 'tourist', guide: 'local guide', storyteller: 'storyteller' }[role]

  return (
    <div className="auth-check-email" role="status" aria-live="polite">
      <div className="auth-check-email-icon" aria-hidden="true">
        <svg viewBox="0 0 48 48" width="30" height="30" fill="none">
          <rect x="6" y="11" width="36" height="26" rx="5" stroke="currentColor" strokeWidth="3" />
          <path d="M8 14l16 12 16-12" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>

      <div className="auth-header-block">
        <span className="auth-role-kicker">ONE LAST STEP</span>
        <h2 id="auth-modal-title" className="auth-heading">Check your inbox</h2>
        <p id="auth-modal-description" className="auth-subtitle">
          We sent a verification link to <strong className="auth-check-email-address">{email}</strong>.
          Confirm it to activate your {roleLabel} account.
        </p>
      </div>

      <ol className="auth-check-email-steps">
        {steps[role].map((step, index) => (
          <li key={step}>
            <span className="auth-check-email-step-number" aria-hidden="true">{index + 1}</span>
            <span>{step}</span>
          </li>
        ))}
      </ol>

      <p className="auth-check-email-tip">
        Can’t find it? Check your spam or promotions folder. The link expires in 24 hours and works once.
      </p>
      {import.meta.env.DEV && (
        <p className="auth-check-email-dev">
          Development tip: when real email isn’t configured, the link is printed in the backend terminal.
        </p>
      )}

      <button type="button" className="auth-submit-button" onClick={onLogin}>
        <span>I’ve confirmed my email, log in</span>
        <span className="auth-submit-arrow" aria-hidden="true">→</span>
      </button>

      <div className="auth-check-email-actions">
        <button
          type="button"
          className="auth-text-button"
          onClick={() => void resend(email)}
          disabled={disabled}
          aria-busy={state === 'sending'}
        >
          {label}
        </button>
        <span aria-hidden="true">·</span>
        <button type="button" className="auth-text-button" onClick={onUseDifferentEmail}>
          Use a different email
        </button>
      </div>
      {message && (
        <p className={state === 'error' ? 'auth-inline-message auth-inline-message--error' : 'auth-inline-message'}>
          {message}
        </p>
      )}
    </div>
  )
}
