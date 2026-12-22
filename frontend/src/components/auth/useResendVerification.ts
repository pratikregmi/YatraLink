import { useCallback, useEffect, useState } from 'react'

import { getApiErrorMessage, resendVerificationEmail } from '../../lib/api'

/** Matches the server's EMAIL_VERIFICATION_RESEND_COOLDOWN_SECONDS default. */
export const RESEND_COOLDOWN_SECONDS = 60

type ResendState = 'idle' | 'sending' | 'sent' | 'error'

export function useResendVerification({ startInCooldown = false } = {}) {
  const [secondsLeft, setSecondsLeft] = useState(startInCooldown ? RESEND_COOLDOWN_SECONDS : 0)
  const [state, setState] = useState<ResendState>('idle')
  const [message, setMessage] = useState('')

  useEffect(() => {
    if (secondsLeft <= 0) {
      return
    }
    const timer = window.setTimeout(() => setSecondsLeft((current) => current - 1), 1000)
    return () => window.clearTimeout(timer)
  }, [secondsLeft])

  const resend = useCallback(async (email: string) => {
    if (!email.trim() || secondsLeft > 0) {
      return
    }
    setState('sending')
    setMessage('')
    try {
      await resendVerificationEmail(email.trim())
      setState('sent')
      setMessage('A new verification link is on its way. It replaces any earlier link.')
      setSecondsLeft(RESEND_COOLDOWN_SECONDS)
    } catch (error) {
      setState('error')
      setMessage(getApiErrorMessage(error, 'We could not send a new email. Please try again.'))
    }
  }, [secondsLeft])

  const label = state === 'sending'
    ? 'Sending...'
    : secondsLeft > 0
      ? `Resend email in ${Math.floor(secondsLeft / 60)}:${String(secondsLeft % 60).padStart(2, '0')}`
      : 'Resend verification email'

  return {
    resend,
    label,
    message,
    state,
    disabled: state === 'sending' || secondsLeft > 0,
  }
}
