import { useEffect, useState } from 'react'

/**
 * Offline support on the app side.
 *
 * The service worker (public/sw.js) keeps the app and public pages available offline. Trip
 * plans are private, so the service worker never caches them; instead the plan pages save a
 * copy here, in this browser's localStorage, tagged with the account that owns it. Logging out
 * removes every saved copy.
 */

const PLANS_KEY = 'yatra-offline-plans'
const PROFILE_KEY = 'yatra-offline-profile'

export function registerServiceWorker() {
  if (!import.meta.env.PROD || typeof navigator === 'undefined' || !('serviceWorker' in navigator)) return
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {
      // Offline support is an extra; the site works without it.
    })
  })
}

export function isOffline() {
  return typeof navigator !== 'undefined' && navigator.onLine === false
}

export function useOnline() {
  const [online, setOnline] = useState(() => !isOffline())
  useEffect(() => {
    const update = () => setOnline(!isOffline())
    window.addEventListener('online', update)
    window.addEventListener('offline', update)
    return () => {
      window.removeEventListener('online', update)
      window.removeEventListener('offline', update)
    }
  }, [])
  return online
}

/** True when a request failed without any answer from the server (offline or unreachable). */
export function isNetworkError(error: unknown) {
  const candidate = error as { isAxiosError?: boolean; response?: unknown } | null
  return Boolean(candidate?.isAxiosError) && !candidate?.response
}

// ---------- saved trip plans ----------

type SavedEntry<T> = { savedAt: string; data: T }

type SavedPlans = {
  userId: number
  summaries?: SavedEntry<unknown>
  plans: Record<string, SavedEntry<unknown>>
}

function read(): SavedPlans | null {
  try {
    const raw = window.localStorage.getItem(PLANS_KEY)
    return raw ? (JSON.parse(raw) as SavedPlans) : null
  } catch {
    return null
  }
}

function write(value: SavedPlans) {
  try {
    window.localStorage.setItem(PLANS_KEY, JSON.stringify(value))
  } catch {
    // Storage full or blocked: the plan still works online.
  }
}

function forUser(userId: number): SavedPlans {
  const current = read()
  // Another account signed in on this browser: start fresh rather than mix their plans.
  return current && current.userId === userId ? current : { userId, plans: {} }
}

export function savePlanOffline<T>(userId: number, planId: number, data: T) {
  const saved = forUser(userId)
  saved.plans[String(planId)] = { savedAt: new Date().toISOString(), data }
  write(saved)
}

export function removeSavedPlan(planId: number) {
  const saved = read()
  if (!saved) return
  delete saved.plans[String(planId)]
  write(saved)
}

export function saveSummariesOffline<T>(userId: number, data: T) {
  const saved = forUser(userId)
  saved.summaries = { savedAt: new Date().toISOString(), data }
  write(saved)
}

/** A saved plan. With no signed-in user (session lost offline), the last account's copy is used. */
export function getSavedPlan<T>(planId: number, userId?: number): SavedEntry<T> | null {
  const saved = read()
  if (!saved || (userId !== undefined && saved.userId !== userId)) return null
  return (saved.plans[String(planId)] as SavedEntry<T> | undefined) ?? null
}

export function getSavedSummaries<T>(userId?: number): SavedEntry<T> | null {
  const saved = read()
  if (!saved || (userId !== undefined && saved.userId !== userId)) return null
  return (saved.summaries as SavedEntry<T> | undefined) ?? null
}

// ---------- last known profile ----------

export function rememberProfile(profile: unknown) {
  try {
    window.sessionStorage.setItem(PROFILE_KEY, JSON.stringify(profile))
  } catch {
    // ignore
  }
}

export function rememberedProfile<T>(): T | null {
  try {
    const raw = window.sessionStorage.getItem(PROFILE_KEY)
    return raw ? (JSON.parse(raw) as T) : null
  } catch {
    return null
  }
}

/** Removes everything saved for offline use. Called on logout. */
export function clearOfflineData() {
  try {
    window.localStorage.removeItem(PLANS_KEY)
    window.sessionStorage.removeItem(PROFILE_KEY)
  } catch {
    // ignore
  }
}

export function formatSavedAt(iso: string) {
  return new Date(iso).toLocaleString('en-GB', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
}
