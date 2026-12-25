import { useEffect, useRef, useState, type FormEvent } from 'react'
import { createPortal } from 'react-dom'

import { getApiErrorMessage } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { goTo, requireTravelerLoginHere } from '../../lib/navigation'
import { MAX_MESSAGE_LENGTH, startConversation } from './api'
import '../rides/rides.css'
import '../rentals/rentals.css'
import './messages.css'

type MessageButtonProps = {
  providerId: number
  name: string
  /** What the traveler is asking about, shown in the dialog. */
  about?: string
  placeholder?: string
  variant?: 'block' | 'small'
}

/** “Message” for travelers: writes the first message, then opens the conversation. */
export function MessageButton({ providerId, name, about, placeholder, variant = 'block' }: MessageButtonProps) {
  const { user } = useAuth()
  const [open, setOpen] = useState(false)

  if (user && user.role !== 'TOURIST') return null

  const label = variant === 'small' ? 'Message' : `Message ${name.split(' ')[0]}`
  return (
    <>
      <button
        type="button"
        className={variant === 'small' ? 'message-button message-button--small' : 'message-button'}
        onClick={() => (user ? setOpen(true) : requireTravelerLoginHere())}
      >
        <span aria-hidden="true">💬</span> {label}
      </button>
      {open && <MessageDialog providerId={providerId} name={name} about={about} placeholder={placeholder} onClose={() => setOpen(false)} />}
    </>
  )
}

type MessageDialogProps = Omit<MessageButtonProps, 'variant'> & { onClose: () => void }

function MessageDialog({ providerId, name, about, placeholder, onClose }: MessageDialogProps) {
  const [body, setBody] = useState('')
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  const textRef = useRef<HTMLTextAreaElement>(null)
  const onCloseRef = useRef(onClose)
  useEffect(() => {
    onCloseRef.current = onClose
  }, [onClose])

  useEffect(() => {
    textRef.current?.focus()
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onCloseRef.current()
    }
    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    window.addEventListener('keydown', onKey)
    return () => {
      document.body.style.overflow = previousOverflow
      window.removeEventListener('keydown', onKey)
    }
  }, [])

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    if (!body.trim()) {
      setError('Write a message first.')
      return
    }
    setSending(true)
    setError('')
    try {
      const thread = await startConversation(providerId, body)
      onCloseRef.current()
      goTo(`/messages/${thread.id}`)
    } catch (sendError) {
      setError(getApiErrorMessage(sendError, 'Could not send your message.'))
      setSending(false)
    }
  }

  return createPortal(
    <div
      className="ride-backdrop"
      onClick={(event) => {
        if (event.target === event.currentTarget) onCloseRef.current()
      }}
    >
      <div className="ride-dialog reserve-dialog" role="dialog" aria-modal="true" aria-labelledby="message-dialog-title">
        <header className="ride-dialog-head">
          <div>
            <span className="ride-eyebrow">💬 New message</span>
            <h2 id="message-dialog-title">Message {name}</h2>
            {about && <p>About {about}</p>}
          </div>
          <button type="button" className="ride-close" onClick={() => onCloseRef.current()} aria-label="Close">
            ×
          </button>
        </header>
        <form className="reserve-form" onSubmit={(event) => void submit(event)}>
          <label className="reserve-notes">
            <span>Your message</span>
            <textarea
              ref={textRef}
              rows={5}
              maxLength={MAX_MESSAGE_LENGTH}
              value={body}
              onChange={(event) => setBody(event.target.value)}
              placeholder={placeholder ?? 'Ask about dates, routes, languages or anything else before you book.'}
            />
          </label>
          <p className="reserve-fineprint">
            Only you and {name.split(' ')[0]} can read this conversation. You’ll get an email when they reply. Never share passwords or card
            details in messages.
          </p>
          {error && (
            <p className="explore-error" role="alert">
              {error}
            </p>
          )}
          <button type="submit" className="tourist-primary tourist-primary--block" disabled={sending}>
            {sending ? 'Sending…' : 'Send message'}
          </button>
        </form>
      </div>
    </div>,
    document.body,
  )
}
