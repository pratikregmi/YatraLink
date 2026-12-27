import { type ChangeEvent, type FormEvent, type ReactNode } from 'react'

import type { AccountKind } from './accountKinds'
import { goTo } from '../../lib/navigation'
import { passwordRules } from './passwordRules'

export type AuthMode = 'signup' | 'login'


const ACCOUNT_COPY: Record<
  AccountKind,
  { label: string; icon: string; signupTitle: string; signupText: string; steps: string[] }
> = {
  tourist: {
    label: 'Tourist',
    icon: '🌍',
    signupTitle: 'Plan your Nepal journey',
    signupText: 'Create your account to discover local services.',
    steps: ['Create account', 'Confirm email', 'Explore Nepal'],
  },
  guide: {
    label: 'Local Guide',
    icon: '🧭',
    signupTitle: 'Share your local expertise',
    signupText: 'Create your account first. You’ll describe your services, languages and areas next.',
    steps: ['Create account', 'Confirm email', 'Build your profile', 'Team review'],
  },
  storyteller: {
    label: 'Storyteller',
    icon: '✍️',
    signupTitle: 'Share your Nepal stories',
    signupText: 'Write about your trips and share photos and videos. An admin approves new storytellers before they publish.',
    steps: ['Create account', 'Confirm email', 'Admin approval', 'Publish stories'],
  },
}

type TouristAuthProps = {
  mode: AuthMode
  selectedRole: AccountKind
  onModeChange: (mode: AuthMode) => void
  onBack: () => void
  form: {
    full_name: string
    email: string
    password: string
    password_confirmation: string
    consent_given: boolean
    service_category: string
  }
  onChange: (event: ChangeEvent<HTMLInputElement | HTMLSelectElement>) => void
  fieldErrors: Partial<Record<
    'full_name' | 'email' | 'password' | 'password_confirmation' | 'consent_given' | 'service_category',
    string
  >>
  passwordVisible: boolean
  onPasswordVisibilityChange: () => void
  error: string
  /** Rendered in place of the plain error, e.g. the "verify your email" notice. */
  notice?: ReactNode
  loading: boolean
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
}

export function TouristAuth({
  mode,
  selectedRole,
  onModeChange,
  onBack,
  form,
  onChange,
  fieldErrors,
  passwordVisible,
  onPasswordVisibilityChange,
  error,
  notice,
  loading,
  onSubmit,
}: TouristAuthProps) {
  const passwordsMatch = form.password_confirmation.length > 0 && form.password === form.password_confirmation
  const copy = ACCOUNT_COPY[selectedRole]
  const roleLabel = copy.label
  const roleIcon = copy.icon

  return (
    <div className="auth-form-screen">
      <div className="auth-header-block">
        <div className="auth-form-heading-row">
          <span className="auth-badge auth-tourist-badge">{roleIcon} {roleLabel} account</span>
          <button type="button" className="auth-change-account" onClick={onBack}>
            Change
          </button>
        </div>
        <h2 id="auth-modal-title" className="auth-heading">
          {mode === 'signup' ? copy.signupTitle : 'Welcome back'}
        </h2>
        <p id="auth-modal-description" className="auth-subtitle">
          {mode === 'signup'
            ? copy.signupText
            : `Log in to your ${roleLabel.toLowerCase()} account with your email and password.`}
        </p>
      </div>

      {mode === 'signup' && (
        <ol className="auth-steps" aria-label="What happens next">
          {copy.steps.map((step, index) => (
            <li key={step} className={index === 0 ? 'auth-step auth-step--current' : 'auth-step'}>
              <span aria-hidden="true">{index + 1}</span>
              {step}
            </li>
          ))}
        </ol>
      )}

      <div className="auth-toggle" role="group" aria-label="Authentication mode">
        <button
          type="button"
          className={mode === 'signup' ? 'auth-toggle-button auth-toggle-button--active' : 'auth-toggle-button'}
          onClick={() => onModeChange('signup')}
          aria-pressed={mode === 'signup'}
        >
          Sign up
        </button>
        <button
          type="button"
          className={mode === 'login' ? 'auth-toggle-button auth-toggle-button--active' : 'auth-toggle-button'}
          onClick={() => onModeChange('login')}
          aria-pressed={mode === 'login'}
        >
          Log in
        </button>
      </div>

      <form className="auth-form" onSubmit={onSubmit} noValidate>
        {mode === 'signup' && (
          <label className="auth-field">
            <span>Full name</span>
            <input
              id="auth-full-name"
              name="full_name"
              autoComplete="name"
              value={form.full_name}
              onChange={onChange}
              placeholder="Your name"
              required
              aria-invalid={Boolean(fieldErrors.full_name)}
              aria-describedby={fieldErrors.full_name ? 'auth-full-name-error' : undefined}
            />
            {fieldErrors.full_name && <span id="auth-full-name-error" className="auth-field-error">{fieldErrors.full_name}</span>}
          </label>
        )}

        <label className="auth-field">
          <span>Email address</span>
          <input
            id="auth-email"
            type="email"
            name="email"
            autoComplete="email"
            value={form.email}
            onChange={onChange}
            placeholder="you@example.com"
            required
            aria-invalid={Boolean(fieldErrors.email)}
            aria-describedby={fieldErrors.email ? 'auth-email-error' : undefined}
          />
          {fieldErrors.email && <span id="auth-email-error" className="auth-field-error">{fieldErrors.email}</span>}
        </label>

        <label className="auth-field">
          <span>Password</span>
          <div className="auth-password-input">
            <input
              id="auth-password"
              type={passwordVisible ? 'text' : 'password'}
              name="password"
              autoComplete={mode === 'signup' ? 'new-password' : 'current-password'}
              value={form.password}
              onChange={onChange}
              placeholder="Enter a secure password"
              required
              aria-invalid={Boolean(fieldErrors.password)}
              aria-describedby={[
                mode === 'signup' ? 'auth-password-rules' : '',
                fieldErrors.password ? 'auth-password-error' : '',
              ].filter(Boolean).join(' ') || undefined}
            />
            <button
              type="button"
              className="auth-password-visibility"
              onClick={onPasswordVisibilityChange}
              aria-label={passwordVisible ? 'Hide password' : 'Show password'}
              aria-pressed={passwordVisible}
            >
              {passwordVisible ? 'Hide' : 'Show'}
            </button>
          </div>
          {fieldErrors.password && <span id="auth-password-error" className="auth-field-error">{fieldErrors.password}</span>}
        </label>

        {mode === 'login' && (
          <button
            type="button"
            className="auth-text-button auth-forgot"
            onClick={() => goTo(`/reset-password${form.email.trim() ? `?email=${encodeURIComponent(form.email.trim())}` : ''}`)}
          >
            Forgot password?
          </button>
        )}

        {mode === 'signup' && (
          <>
            <ul id="auth-password-rules" className="auth-password-rules" aria-label="Password requirements">
              {passwordRules.map((rule) => {
                const met = rule.test(form.password)
                return (
                  <li key={rule.key} className={met ? 'auth-password-rule auth-password-rule--met' : 'auth-password-rule'}>
                    <span className="auth-password-rule-mark" aria-hidden="true">{met ? '✓' : ''}</span>
                    {rule.label}
                    <span className="auth-visually-hidden">{met ? ' (done)' : ' (missing)'}</span>
                  </li>
                )
              })}
            </ul>
            <label className="auth-field">
              <span>Confirm password</span>
              <input
                id="auth-password-confirmation"
                type={passwordVisible ? 'text' : 'password'}
                name="password_confirmation"
                autoComplete="new-password"
                value={form.password_confirmation}
                onChange={onChange}
                placeholder="Re-enter your password"
                required
                aria-invalid={Boolean(fieldErrors.password_confirmation)}
                aria-describedby={fieldErrors.password_confirmation ? 'auth-password-confirmation-error' : undefined}
              />
              {fieldErrors.password_confirmation
                ? <span id="auth-password-confirmation-error" className="auth-field-error">{fieldErrors.password_confirmation}</span>
                : passwordsMatch && <span className="auth-field-success">✓ Passwords match</span>}
            </label>
            <label className="auth-consent-field">
              <input
                id="auth-consent"
                type="checkbox"
                name="consent_given"
                checked={form.consent_given}
                onChange={onChange}
                required
                aria-invalid={Boolean(fieldErrors.consent_given)}
                aria-describedby={fieldErrors.consent_given ? 'auth-consent-error' : undefined}
              />
              <span>I agree to the YatraOne terms and privacy policy.</span>
            </label>
            {fieldErrors.consent_given && <span id="auth-consent-error" className="auth-field-error">{fieldErrors.consent_given}</span>}
          </>
        )}

        {notice ?? (error && <p className="auth-form-error" role="alert" aria-live="assertive">{error}</p>)}

        <button type="submit" className="auth-submit-button" disabled={loading} aria-busy={loading}>
          {loading && <span className="auth-spinner" aria-hidden="true" />}
          <span>
            {loading
              ? mode === 'signup'
                ? 'Creating your account...'
                : 'Logging in...'
              : mode === 'signup'
                ? `Create ${roleLabel} Account`
                : 'Log in'}
          </span>
          {!loading && <span className="auth-submit-arrow" aria-hidden="true">→</span>}
        </button>
      </form>
    </div>
  )
}
