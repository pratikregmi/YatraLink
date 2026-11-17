import { type ChangeEvent, type FormEvent } from 'react'

export type AuthMode = 'signup' | 'login'

type TouristAuthProps = {
  mode: AuthMode
  selectedRole: 'tourist' | 'guide'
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
  loading,
  onSubmit,
}: TouristAuthProps) {
  const roleLabel = selectedRole === 'guide' ? 'Local Guide' : 'Tourist'
  const roleIcon = selectedRole === 'guide' ? '🧭' : '🌍'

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
          {mode === 'signup'
            ? selectedRole === 'guide'
              ? 'Share your local expertise'
              : 'Plan your Nepal journey'
            : 'Welcome back'}
        </h2>
        <p id="auth-modal-description" className="auth-subtitle">
          {mode === 'signup'
            ? selectedRole === 'guide'
              ? 'Create your account and connect with travelers.'
              : 'Create your account to discover trusted local services.'
            : `Log in to your ${roleLabel.toLowerCase()} account.`}
        </p>
      </div>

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
                mode === 'signup' ? 'auth-password-hint' : '',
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

        {mode === 'signup' && (
          <>
            <p id="auth-password-hint" className="auth-password-hint">
              Use 8+ characters, one uppercase letter, one number, and one symbol.
            </p>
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
              {fieldErrors.password_confirmation && <span id="auth-password-confirmation-error" className="auth-field-error">{fieldErrors.password_confirmation}</span>}
            </label>
            {selectedRole === 'guide' && (
              <label className="auth-field">
                <span>What service will you offer?</span>
                <select
                  id="auth-service-category"
                  name="service_category"
                  value={form.service_category}
                  onChange={onChange}
                  required
                  aria-invalid={Boolean(fieldErrors.service_category)}
                  aria-describedby={fieldErrors.service_category ? 'auth-service-category-error' : undefined}
                >
                  <option value="">Choose a service</option>
                  <option value="guide">Local guide</option>
                  <option value="sherpa">Sherpa</option>
                  <option value="trekking_guide">Trekking guide</option>
                  <option value="porter">Porter</option>
                  <option value="driver">Driver</option>
                </select>
                {fieldErrors.service_category && <span id="auth-service-category-error" className="auth-field-error">{fieldErrors.service_category}</span>}
              </label>
            )}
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
              <span>I agree to the YatraLink terms and privacy policy.</span>
            </label>
            {fieldErrors.consent_given && <span id="auth-consent-error" className="auth-field-error">{fieldErrors.consent_given}</span>}
          </>
        )}

        {error && <p className="auth-form-error" role="alert" aria-live="assertive">{error}</p>}

        <button type="submit" className="auth-submit-button" disabled={loading} aria-busy={loading}>
          {loading && <span className="auth-spinner" aria-hidden="true" />}
          <span>
            {loading
              ? mode === 'signup'
                ? 'Creating your account...'
                : 'Logging in...'
              : mode === 'signup'
                ? `Create ${selectedRole === 'guide' ? 'Local Guide' : 'Tourist'} Account`
                : 'Log in'}
          </span>
          {!loading && <span className="auth-submit-arrow" aria-hidden="true">→</span>}
        </button>
      </form>
    </div>
  )
}
