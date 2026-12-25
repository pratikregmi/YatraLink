import { useEffect, useState } from 'react'

import { apiClient } from '../../lib/api'

export const MAX_MESSAGE_LENGTH = 2000

export type OtherParty = {
  name: string
  role: 'provider' | 'traveler'
  provider_id: number | null
  category: string | null
}

export type Message = {
  id: number
  body: string | null
  mine: boolean
  removed: boolean
  reported: boolean
  created_at: string
}

export type ConversationSummary = {
  id: number
  other: OtherParty
  last_message: string | null
  last_message_mine: boolean
  last_message_at: string | null
  unread: number
}

export type Thread = {
  id: number
  other: OtherParty
  messages: Message[]
  can_send: boolean
  closed_reason: string
}

export type AdminReportedMessage = {
  id: number
  conversation_id: number
  body: string | null
  removed: boolean
  sender_name: string
  sender_email: string
  sender_role: string
  reported_by_name: string | null
  traveler_name: string
  provider_name: string
  created_at: string
  reported_at: string | null
  removed_at: string | null
}

export async function listConversations() {
  return (await apiClient.get('/messages/conversations')).data as ConversationSummary[]
}

export async function getThread(id: number) {
  return (await apiClient.get(`/messages/conversations/${id}`)).data as Thread
}

export async function startConversation(providerId: number, body: string) {
  return (await apiClient.post('/messages/conversations', { provider_id: providerId, body })).data as Thread
}

export async function sendMessage(conversationId: number, body: string) {
  return (await apiClient.post(`/messages/conversations/${conversationId}/messages`, { body })).data as Thread
}

export async function reportMessage(messageId: number) {
  await apiClient.post(`/messages/${messageId}/report`)
}

export async function getUnreadCount() {
  return ((await apiClient.get('/messages/unread-count')).data as { unread: number }).unread
}

export async function listReportedMessages(includeRemoved = false) {
  return (await apiClient.get('/admin/messages/reported', { params: includeRemoved ? { include_removed: true } : undefined })).data as AdminReportedMessage[]
}

export async function removeReportedMessage(id: number) {
  return (await apiClient.post(`/admin/messages/${id}/remove`)).data as AdminReportedMessage
}

export async function dismissMessageReport(id: number) {
  return (await apiClient.post(`/admin/messages/${id}/dismiss`)).data as AdminReportedMessage
}

// ---------- unread badge ----------

const UNREAD_EVENT = 'yatra-unread-changed'
const UNREAD_POLL_MS = 60_000

/** Ask every unread badge on the page to check again (after a thread is opened, say). */
export function refreshUnread() {
  window.dispatchEvent(new Event(UNREAD_EVENT))
}

export function canUseMessages(role: string | undefined) {
  return role === 'TOURIST' || role === 'LOCAL_GUIDE' || role === 'PROVIDER'
}

/** Unread messages for the signed-in traveler or guide; 0 for everyone else. */
export function useUnreadMessages(role: string | undefined) {
  const [count, setCount] = useState(0)
  const enabled = canUseMessages(role)

  useEffect(() => {
    if (!enabled) return
    let alive = true
    const check = () => {
      if (document.visibilityState === 'hidden' || !navigator.onLine) return
      getUnreadCount()
        .then((value) => {
          if (alive) setCount(value)
        })
        .catch(() => undefined)
    }
    check()
    const timer = window.setInterval(check, UNREAD_POLL_MS)
    window.addEventListener(UNREAD_EVENT, check)
    document.addEventListener('visibilitychange', check)
    return () => {
      alive = false
      window.clearInterval(timer)
      window.removeEventListener(UNREAD_EVENT, check)
      document.removeEventListener('visibilitychange', check)
    }
  }, [enabled])

  return enabled ? count : 0
}

export function formatMessageTime(value: string | null) {
  if (!value) return ''
  const date = new Date(value)
  const now = new Date()
  const sameDay = date.toDateString() === now.toDateString()
  const time = date.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' })
  if (sameDay) return time
  const sameYear = date.getFullYear() === now.getFullYear()
  return `${date.toLocaleDateString(undefined, { day: 'numeric', month: 'short', ...(sameYear ? {} : { year: 'numeric' }) })}, ${time}`
}
