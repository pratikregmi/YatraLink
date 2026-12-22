/* oxlint-disable react/set-state-in-effect */

import {
  type ChangeEvent,
  type FormEvent,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
} from 'react'

import { useAuth } from '../../lib/auth'
import {
  getApiErrorMessage,
  getApiErrorStatus,
  type ProviderCategory,
  type UserResponse,
} from '../../lib/api'
import './AuthModal.css'
import './AuthVerification.css'
import { CheckEmailPanel } from './CheckEmailPanel'
import { RoleSelection } from './RoleSelection'
import { isStrongPassword } from './passwordRules'
import { TouristAuth, type AuthMode } from './TouristAuth'
import { useResendVerification } from './useResendVerification'

type AuthModalProps = {
  isOpen: boolean
  navigate: (path: string) => void
  initialRole?: 'tourist' | 'guide'
  initialMode?: AuthMode
  /** Pre-fills the email field, e.g. after confirming an email address. */
  initialEmail?: string
  onClose: () => void
  onAuthenticated: (user: UserResponse) => void
  onLogout: () => void
  user: UserResponse | null
}

const initialForm: {
  full_name: string
  email: string
  password: string
  password_confirmation: string
  consent_given: boolean
  service_category: ProviderCategory | ''
} = {
  full_name: '',
  email: '',
  password: '',
  password_confirmation: '',
  consent_given: false,
  service_category: '',
}

type AuthField = keyof typeof initialForm
type AuthFieldErrors = Partial<Record<AuthField, string>>

function isAuthField(name: string): name is AuthField {
  return [
    'full_name',
    'email',
    'password',
    'password_confirmation',
    'consent_given',
    'service_category',
  ].includes(name)
}

function isProviderCategory(value: string): value is ProviderCategory {
  return ['guide', 'sherpa', 'trekking_guide', 'porter', 'driver'].includes(value)
}

function VerifyEmailNotice({ email }: { email: string }) {
  const { resend, label, message, state, disabled } = useResendVerification()

  return (
    <div className="auth-verify-notice" role="alert">
      <strong>Please confirm your email first.</strong>
      <p>
        We sent a verification link to {email || 'your email'} when you signed up. Open it to activate your
        account, then log in here.
      </p>
      <button
        type="button"
        className="auth-text-button"
        onClick={() => void resend(email)}
        disabled={disabled || !email.trim()}
        aria-busy={state === 'sending'}
      >
        {label}
      </button>
      {message && (
        <p className={state === 'error' ? 'auth-inline-message auth-inline-message--error' : 'auth-inline-message'}>
          {message}
        </p>
      )}
    </div>
  )
}

export function AuthModal({
  isOpen,
  navigate,
  initialRole,
  initialMode,
  initialEmail,
  onClose,
  onAuthenticated,
  onLogout,
  user,
}: AuthModalProps) {
  const { login, signup } = useAuth()
  const [mode, setMode] = useState<AuthMode>(initialMode ?? 'signup')
  const [selectedRole, setSelectedRole] = useState<'tourist' | 'guide'>(initialRole ?? 'tourist')
  const [form, setForm] = useState(() => ({ ...initialForm, email: initialEmail ?? '' }))
  const [fieldErrors, setFieldErrors] = useState<AuthFieldErrors>({})
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [passwordVisible, setPasswordVisible] = useState(false)
  const [successProfile, setSuccessProfile] = useState<UserResponse | null>(null)
  const [screen, setScreen] = useState<'roles' | 'form' | 'check-email'>(() => initialRole ? 'form' : 'roles')
  const [pendingEmail, setPendingEmail] = useState('')
  const [needsVerification, setNeedsVerification] = useState(false)
  const [shouldRender, setShouldRender] = useState(isOpen)
  const [visible, setVisible] = useState(false)
  const dialogRef = useRef<HTMLDivElement>(null)
  const closeButtonRef = useRef<HTMLButtonElement>(null)
  const onCloseRef = useRef(onClose)

  useEffect(() => {
    onCloseRef.current = onClose
  }, [onClose])

  useEffect(() => {
    if (isOpen) {
      setShouldRender(true)
      setVisible(false)
      const frame = window.requestAnimationFrame(() => setVisible(true))
      return () => window.cancelAnimationFrame(frame)
    }

    setVisible(false)
    const closeDelay = window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 250
    const timer = window.setTimeout(() => setShouldRender(false), closeDelay)
    return () => window.clearTimeout(timer)
  }, [isOpen])

  useEffect(() => {
    if (!isOpen) {
      setMode(initialMode ?? 'signup')
      setSelectedRole(initialRole ?? 'tourist')
      setScreen(initialRole ? 'form' : 'roles')
      setForm(initialForm)
      setFieldErrors({})
      setError('')
      setLoading(false)
      setPasswordVisible(false)
      setSuccessProfile(null)
      setPendingEmail('')
      setNeedsVerification(false)
    }
  }, [initialMode, initialRole, isOpen])

  useLayoutEffect(() => {
    if (!isOpen || !shouldRender) {
      return
    }

    const previouslyFocused = document.activeElement instanceof HTMLElement
      ? document.activeElement
      : null
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onCloseRef.current()
        return
      }

      if (event.key !== 'Tab') {
        return
      }

      const focusableElements = Array.from(
        dialogRef.current?.querySelectorAll<HTMLElement>(
          'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ) ?? [],
      ).filter((element) => element.getClientRects().length > 0)
      const firstElement = focusableElements[0]
      const lastElement = focusableElements[focusableElements.length - 1]

      if (!firstElement || !lastElement) {
        event.preventDefault()
        closeButtonRef.current?.focus()
        return
      }

      if (event.shiftKey && (document.activeElement === firstElement || !dialogRef.current?.contains(document.activeElement))) {
        event.preventDefault()
        lastElement.focus()
      } else if (!event.shiftKey && document.activeElement === lastElement) {
        event.preventDefault()
        firstElement.focus()
      }
    }

    window.addEventListener('keydown', handleKeyDown)
    const firstInput = dialogRef.current?.querySelector<HTMLElement>(
      'input:not([type="checkbox"]), select',
    )
    const firstRole = dialogRef.current?.querySelector<HTMLElement>(
      '.auth-role-card:not(:disabled)',
    )
    const primaryAction = dialogRef.current?.querySelector<HTMLElement>(
      '.auth-check-email .auth-submit-button',
    )
    ;(firstInput ?? firstRole ?? primaryAction ?? closeButtonRef.current)?.focus()

    return () => {
      window.removeEventListener('keydown', handleKeyDown)
      document.body.style.overflow = previousOverflow
      if (previouslyFocused?.isConnected) {
        previouslyFocused.focus()
      }
    }
  }, [isOpen, screen, shouldRender])

  const handleInputChange = (event: ChangeEvent<HTMLInputElement | HTMLSelectElement>) => {
    const target = event.target
    const { name, value } = target
    if (!isAuthField(name)) {
      return
    }

    if (name === 'consent_given' && target instanceof HTMLInputElement) {
      const consentGiven = target.checked
      setForm((current) => ({ ...current, consent_given: consentGiven }))
    } else if (name === 'service_category') {
      if (value === '' || isProviderCategory(value)) {
        setForm((current) => ({ ...current, service_category: value }))
      }
    } else if (name !== 'consent_given') {
      setForm((current) => ({ ...current, [name]: value }))
    }

    setFieldErrors((current) => {
      const next = { ...current }
      delete next[name]
      return next
    })
    if (name === 'email') {
      setNeedsVerification(false)
    }
  }

  const handleAuthSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const nextErrors: AuthFieldErrors = {}

    if (mode === 'signup') {
      if (!form.full_name.trim()) {
        nextErrors.full_name = 'Enter your full name.'
      }

      if (!isStrongPassword(form.password)) {
        nextErrors.password = 'Your password needs every item in the checklist below.'
      }

      if (!form.password_confirmation) {
        nextErrors.password_confirmation = 'Confirm your password.'
      } else if (form.password !== form.password_confirmation) {
        nextErrors.password_confirmation = 'Your passwords do not match.'
      }

      if (!form.consent_given) {
        nextErrors.consent_given = 'Please accept the terms to create an account.'
      }
    }

    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email.trim())) {
      nextErrors.email = 'Enter a valid email address.'
    }

    if (!form.password) {
      nextErrors.password = 'Enter your password.'
    }

    setFieldErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) {
      return
    }

    setLoading(true)
    setError('')
    setNeedsVerification(false)
    try {
      const selectedRoleValue = selectedRole === 'guide' ? 'LOCAL_GUIDE' : 'TOURIST'

      if (mode === 'signup') {
        const result = await signup({
          full_name: form.full_name,
          email: form.email.trim(),
          password: form.password,
          password_confirmation: form.password_confirmation,
          role: selectedRoleValue,
          consent_given: form.consent_given,
          service_category: selectedRole === 'guide'
            ? form.service_category || undefined
            : undefined,
        })
        if (result.status === 'verification_sent') {
          setPendingEmail(result.profile.email)
          setForm(initialForm)
          setPasswordVisible(false)
          setScreen('check-email')
          return
        }
        setSuccessProfile(result.profile)
        return
      }

      const profile = await login({
        email: form.email.trim(),
        password: form.password,
        role: selectedRoleValue,
      })
      onAuthenticated(profile)
    } catch (submissionError) {
      const message = getApiErrorMessage(submissionError, 'Unable to complete authentication.')
      if (mode === 'login' && getApiErrorStatus(submissionError) === 403 && /verification required/i.test(message)) {
        setNeedsVerification(true)
      } else {
        setError(message)
      }
    } finally {
      setLoading(false)
    }
  }

  const handleRoleSelect = (role: 'tourist' | 'guide') => {
    setSelectedRole(role)
    setScreen('form')
    setForm((current) => ({ ...initialForm, email: current.email }))
    setError('')
    setFieldErrors({})
    setNeedsVerification(false)
    navigate(`/${role}/${mode}`)
  }

  const handleBackToRoles = () => {
    setScreen('roles')
    setSelectedRole('tourist')
    setForm(initialForm)
    setFieldErrors({})
    setError('')
    setNeedsVerification(false)
    navigate('/')
  }

  const goToLoginAfterSignup = () => {
    setMode('login')
    setScreen('form')
    setForm({ ...initialForm, email: pendingEmail })
    setFieldErrors({})
    setError('')
    navigate(`/${selectedRole}/login`)
  }

  const useDifferentEmail = () => {
    setMode('signup')
    setScreen('form')
    setForm(initialForm)
    setPendingEmail('')
    navigate(`/${selectedRole}/signup`)
  }

  if (!shouldRender) {
    return null
  }

  return (
    <div
      className={`auth-modal-backdrop${visible ? ' auth-modal-backdrop--visible' : ''}`}
      onClick={(event) => {
        if (event.target === event.currentTarget) {
          onCloseRef.current()
        }
      }}
    >
      <div
        className="auth-modal"
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="auth-modal-title"
        aria-describedby="auth-modal-description"
      >
        <button
          ref={closeButtonRef}
          type="button"
          className="auth-close-button"
          onClick={() => onCloseRef.current()}
          aria-label="Close modal"
        >
          ×
        </button>

        {!user && screen === 'roles' ? (
          <RoleSelection
            mode={mode}
            onModeChange={(nextMode) => {
              setMode(nextMode)
              setError('')
              setNeedsVerification(false)
            }}
            onSelectTourist={() => handleRoleSelect('tourist')}
            onSelectGuide={() => handleRoleSelect('guide')}
          />
        ) : !user && screen === 'check-email' ? (
          <CheckEmailPanel
            email={pendingEmail}
            role={selectedRole}
            onLogin={goToLoginAfterSignup}
            onUseDifferentEmail={useDifferentEmail}
          />
        ) : successProfile ? (
          <div className="auth-success" role="status">
            <span className="auth-success-icon" aria-hidden="true">✓</span>
            <h2 id="auth-modal-title" className="auth-heading">Your account is ready.</h2>
            <p id="auth-modal-description" className="auth-subtitle">
              Welcome to YatraLink, {successProfile.full_name}.
            </p>
            <button
              type="button"
              className="auth-submit-button"
              onClick={() => onAuthenticated(successProfile)}
            >
              Continue to your account
            </button>
          </div>
        ) : user ? (
          <div className="auth-user-panel">
            <span id="auth-modal-title" className="auth-visually-hidden">Your YatraLink account</span>
            <div className="auth-user-pill">{user.role}</div>
            <h3>{user.full_name}</h3>
            <p>{user.email}</p>
            <button type="button" className="auth-logout-button" onClick={onLogout}>
              Log out
            </button>
          </div>
        ) : (
          <TouristAuth
            mode={mode}
            selectedRole={selectedRole}
            onModeChange={(nextMode) => {
              setMode(nextMode)
              setError('')
              setFieldErrors({})
              setNeedsVerification(false)
              navigate(`/${selectedRole}/${nextMode}`)
            }}
            onBack={handleBackToRoles}
            form={form}
            onChange={handleInputChange}
            fieldErrors={fieldErrors}
            passwordVisible={passwordVisible}
            onPasswordVisibilityChange={() => setPasswordVisible((current) => !current)}
            error={error}
            notice={needsVerification ? <VerifyEmailNotice email={form.email} /> : undefined}
            loading={loading}
            onSubmit={handleAuthSubmit}
          />
        )}
      </div>
    </div>
  )
}
