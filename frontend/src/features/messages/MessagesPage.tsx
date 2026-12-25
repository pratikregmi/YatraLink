import { useCallback, useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from 'react'

import { getApiErrorMessage, getApiErrorStatus } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { isNetworkError } from '../../lib/offline'
import { CATEGORY_LABELS, initials } from '../explore/labels'
import { TouristShell } from '../explore/TouristShell'
import {
  canUseMessages,
  formatMessageTime,
  getThread,
  listConversations,
  MAX_MESSAGE_LENGTH,
  refreshUnread,
  reportMessage,
  sendMessage,
  type ConversationSummary,
  type OtherParty,
  type Thread,
} from './api'
import './messages.css'

const POLL_MS = 15_000

type MessagesPageProps = {
  conversationId: number | null
  navigate: (path: string) => void
  onRequireLogin: () => void
}

function otherLabel(other: OtherParty) {
  if (other.role === 'traveler') return 'Traveler'
  return other.category ? (CATEGORY_LABELS[other.category as keyof typeof CATEGORY_LABELS] ?? 'Guide') : 'Guide'
}

/** Run `task` now and every POLL_MS while the tab is visible. */
function usePolling(task: () => void, enabled: boolean) {
  const taskRef = useRef(task)
  useEffect(() => {
    taskRef.current = task
  }, [task])

  useEffect(() => {
    if (!enabled) return
    const run = () => {
      if (document.visibilityState !== 'hidden') taskRef.current()
    }
    run()
    const timer = window.setInterval(run, POLL_MS)
    document.addEventListener('visibilitychange', run)
    return () => {
      window.clearInterval(timer)
      document.removeEventListener('visibilitychange', run)
    }
  }, [enabled])
}

export function MessagesPage({ conversationId, navigate, onRequireLogin }: MessagesPageProps) {
  const { user } = useAuth()
  const allowed = canUseMessages(user?.role)
  const isTraveler = user?.role === 'TOURIST'
  const [conversations, setConversations] = useState<ConversationSummary[] | null>(null)
  const [listError, setListError] = useState('')

  const loadList = useCallback(() => {
    listConversations()
      .then((data) => {
        setConversations(data)
        setListError('')
      })
      .catch((error) => setListError(isNetworkError(error) ? 'You’re offline. Messages will load when you’re back online.' : getApiErrorMessage(error, 'Could not load your messages.')))
  }, [])

  usePolling(loadList, Boolean(user && allowed))

  if (!user) {
    return (
      <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="messages">
        <div className="guides-locked guides-locked--page">
          <span aria-hidden="true">💬</span>
          <div>
            <strong>Log in to see your messages</strong>
            <p>Travelers can message guides and rental owners before booking.</p>
          </div>
          <button type="button" className="tourist-primary" onClick={onRequireLogin}>Log in</button>
        </div>
      </TouristShell>
    )
  }

  if (!allowed) {
    return (
      <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="messages">
        <div className="explore-empty explore-empty--page">
          <strong>Messages are for traveler and guide accounts.</strong>
          <button type="button" className="tourist-primary" onClick={() => navigate('/')}>Back to home</button>
        </div>
      </TouristShell>
    )
  }

  const open = (id: number) => {
    navigate(`/messages/${id}`)
    window.scrollTo({ top: 0 })
  }

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="messages">
      <section className={`messages-page${conversationId ? ' messages-page--thread' : ''}`}>
        <aside className="messages-list" aria-label="Conversations">
          <header className="messages-list-head">
            <span className="explore-eyebrow">Inbox</span>
            <h1>Messages</h1>
          </header>
          {listError && <p className="explore-error" role="alert">{listError}</p>}
          {conversations === null && !listError && <p className="booking-note">Loading…</p>}
          {conversations?.length === 0 && (
            <div className="messages-empty">
              <strong>No messages yet</strong>
              {isTraveler ? (
                <>
                  <p>Ask a guide or rental owner a question before you book. Look for the Message button on their profile.</p>
                  <button type="button" className="tourist-primary" onClick={() => navigate('/explore')}>Find a guide</button>
                </>
              ) : (
                <p>When a traveler messages you, the conversation appears here and you’ll get an email.</p>
              )}
            </div>
          )}
          <ul>
            {conversations?.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  className={`messages-list-item${item.id === conversationId ? ' is-active' : ''}${item.unread ? ' is-unread' : ''}`}
                  aria-current={item.id === conversationId ? 'true' : undefined}
                  onClick={() => open(item.id)}
                >
                  <span className="messages-avatar" aria-hidden="true">{initials(item.other.name)}</span>
                  <span className="messages-list-text">
                    <span className="messages-list-top">
                      <strong>{item.other.name}</strong>
                      <small>{formatMessageTime(item.last_message_at)}</small>
                    </span>
                    <span className="messages-list-role">{otherLabel(item.other)}</span>
                    <span className="messages-list-preview">
                      {item.last_message_mine ? 'You: ' : ''}
                      {item.last_message}
                    </span>
                  </span>
                  {item.unread > 0 && <span className="messages-unread" aria-label={`${item.unread} unread`}>{item.unread}</span>}
                </button>
              </li>
            ))}
          </ul>
        </aside>

        <div className="messages-thread-pane">
          {conversationId ? (
            <ThreadView
              key={conversationId}
              conversationId={conversationId}
              navigate={navigate}
              isTraveler={isTraveler}
              onChanged={loadList}
            />
          ) : (
            <div className="messages-placeholder">
              <span aria-hidden="true">💬</span>
              <p>Choose a conversation to read it.</p>
            </div>
          )}
        </div>
      </section>
    </TouristShell>
  )
}

type ThreadViewProps = {
  conversationId: number
  navigate: (path: string) => void
  isTraveler: boolean
  onChanged: () => void
}

function ThreadView({ conversationId, navigate, isTraveler, onChanged }: ThreadViewProps) {
  const [thread, setThread] = useState<Thread | null>(null)
  const [missing, setMissing] = useState(false)
  const [error, setError] = useState('')
  const [body, setBody] = useState('')
  const [sending, setSending] = useState(false)
  const [reporting, setReporting] = useState<number | null>(null)
  const scrollRef = useRef<HTMLDivElement>(null)
  const lastSeen = useRef<number | null>(null)

  const load = useCallback(() => {
    getThread(conversationId)
      .then((data) => {
        setThread(data)
        setError('')
        refreshUnread()
        onChanged()
      })
      .catch((loadError) => {
        if (getApiErrorStatus(loadError) === 404) setMissing(true)
        else setError(isNetworkError(loadError) ? 'You’re offline. This conversation will update when you’re back online.' : getApiErrorMessage(loadError, 'Could not load this conversation.'))
      })
  }, [conversationId, onChanged])

  usePolling(load, !missing)

  const newest = thread?.messages.at(-1)?.id ?? null
  useEffect(() => {
    if (newest !== null && newest !== lastSeen.current) {
      lastSeen.current = newest
      const box = scrollRef.current
      if (box) box.scrollTop = box.scrollHeight
    }
  }, [newest])

  const submit = async (event?: FormEvent) => {
    event?.preventDefault()
    if (!body.trim() || sending) return
    setSending(true)
    setError('')
    try {
      setThread(await sendMessage(conversationId, body))
      setBody('')
      onChanged()
    } catch (sendError) {
      setError(getApiErrorMessage(sendError, 'Could not send your message.'))
    } finally {
      setSending(false)
    }
  }

  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault()
      void submit()
    }
  }

  const report = async (messageId: number) => {
    if (!window.confirm('Report this message to the YatraOne team? They will read it and may remove it.')) return
    setReporting(messageId)
    try {
      await reportMessage(messageId)
      load()
    } catch (reportError) {
      setError(getApiErrorMessage(reportError, 'Could not report this message.'))
    } finally {
      setReporting(null)
    }
  }

  const back = (
    <button type="button" className="tourist-link-button messages-back" onClick={() => navigate('/messages')}>
      ← All messages
    </button>
  )

  if (missing) {
    return (
      <div className="messages-placeholder">
        {back}
        <p>This conversation doesn’t exist or isn’t yours.</p>
      </div>
    )
  }

  if (!thread) {
    return (
      <div className="messages-placeholder">
        {back}
        {error ? <p className="explore-error" role="alert">{error}</p> : <p>Loading…</p>}
      </div>
    )
  }

  const other = thread.other
  return (
    <div className="messages-thread">
      <header className="messages-thread-head">
        {back}
        <span className="messages-avatar" aria-hidden="true">{initials(other.name)}</span>
        <div>
          <h2>{other.name}</h2>
          <span>{otherLabel(other)}</span>
        </div>
        {isTraveler && other.provider_id && (
          <button type="button" className="tourist-link-button messages-profile-link" onClick={() => navigate(`/guides/${other.provider_id}`)}>
            View profile →
          </button>
        )}
      </header>

      <div className="messages-scroll" ref={scrollRef}>
      <ol className="messages-bubbles" aria-live="polite">
        {thread.messages.map((message) => (
          <li key={message.id} className={`messages-bubble${message.mine ? ' messages-bubble--mine' : ''}${message.removed ? ' messages-bubble--removed' : ''}`}>
            {message.removed ? <p>Message removed by YatraOne</p> : <p>{message.body}</p>}
            <span className="messages-bubble-meta">
              <time dateTime={message.created_at}>{formatMessageTime(message.created_at)}</time>
              {!message.mine && !message.removed && (
                message.reported ? (
                  <em>Reported</em>
                ) : (
                  <button type="button" disabled={reporting === message.id} onClick={() => void report(message.id)}>
                    Report
                  </button>
                )
              )}
            </span>
          </li>
        ))}
      </ol>
      </div>

      {error && <p className="explore-error" role="alert">{error}</p>}

      {thread.can_send ? (
        <form className="messages-composer" onSubmit={(event) => void submit(event)}>
          <label className="auth-visually-hidden" htmlFor="message-body">Write a message</label>
          <textarea
            id="message-body"
            rows={2}
            maxLength={MAX_MESSAGE_LENGTH}
            value={body}
            placeholder="Write a message…"
            onChange={(event) => setBody(event.target.value)}
            onKeyDown={onKeyDown}
          />
          <button type="submit" className="tourist-primary" disabled={sending || !body.trim()}>
            {sending ? 'Sending…' : 'Send'}
          </button>
        </form>
      ) : (
        <p className="messages-closed" role="status">{thread.closed_reason}</p>
      )}
      <p className="messages-safety">
        <span className="messages-keys">Enter sends, Shift+Enter adds a new line. </span>Never share passwords or card details in messages.
      </p>
    </div>
  )
}
