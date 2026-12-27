import { apiClient } from '../../lib/api'
import { destinationPhoto, photoByKey, type Photo } from '../explore/photos'

export type ItemKind = 'destination' | 'stay' | 'guide' | 'vehicle' | 'culture' | 'food' | 'note'

export type PlanItem = {
  id: number
  day: number | null
  kind: ItemKind
  ref: string
  note: string
  available: boolean
  target: { title: string; subtitle: string; destination_slug: string; photo: string } | null
}

export type Plan = {
  id: number
  title: string
  start_date: string | null
  day_count: number
  notes: string
  updated_at: string
  items: PlanItem[]
  /** Only on your own plans. Null while sharing is off. */
  share_token: string | null
}

export type SharedPlanItem = Omit<PlanItem, 'id'>

export type SharedPlan = {
  title: string
  start_date: string | null
  day_count: number
  notes: string
  owner_first_name: string
  updated_at: string
  items: SharedPlanItem[]
}

export type PlanSummary = {
  id: number
  title: string
  start_date: string | null
  day_count: number
  item_count: number
  places: string[]
  updated_at: string
}

export const KIND_ICON: Record<ItemKind, string> = {
  destination: '📍',
  stay: '🛏️',
  guide: '🧭',
  vehicle: '🛵',
  culture: '🎎',
  food: '🍲',
  note: '📝',
}

export const KIND_LABEL: Record<ItemKind, string> = {
  destination: 'Place',
  stay: 'Stay',
  guide: 'Guide',
  vehicle: 'Rental',
  culture: 'Culture',
  food: 'Food',
  note: 'Note',
}

/** Where an item's own page is on the site. */
export function itemPath(item: Pick<PlanItem, 'kind' | 'ref' | 'target'>): string | null {
  const target = item.target
  if (!target) return null
  switch (item.kind) {
    case 'destination':
      return `/explore/${item.ref}`
    case 'stay':
      return `/stays?q=${encodeURIComponent(target.title)}`
    case 'guide':
      return `/guides/${item.ref}`
    case 'vehicle':
      return target.destination_slug ? `/rentals?destination=${target.destination_slug}` : '/rentals'
    case 'culture':
      return `/cultures/${item.ref}`
    case 'food':
      return `/food#dish-${item.ref}`
    default:
      return null
  }
}

export function itemPhoto(item: Pick<PlanItem, 'kind' | 'ref' | 'target'>): Photo | undefined {
  if (!item.target) return undefined
  if (item.kind === 'destination') return destinationPhoto(item.ref)
  return item.target.photo ? photoByKey(item.target.photo) : undefined
}

/** Calendar date of a plan day, as YYYY-MM-DD, or null when the plan has no start date. */
export function dayDate(plan: Pick<Plan, 'start_date'>, day: number): string | null {
  if (!plan.start_date) return null
  const date = new Date(`${plan.start_date}T00:00:00Z`)
  date.setUTCDate(date.getUTCDate() + day - 1)
  return date.toISOString().slice(0, 10)
}

export function formatPlanDate(iso: string, withWeekday = false) {
  return new Date(`${iso}T00:00:00Z`).toLocaleDateString('en-GB', {
    weekday: withWeekday ? 'short' : undefined,
    day: 'numeric',
    month: 'short',
    timeZone: 'UTC',
  })
}

export async function listPlans() {
  const response = await apiClient.get('/plans')
  return response.data as PlanSummary[]
}

export async function createPlan(input: { title: string; start_date?: string | null; day_count?: number }) {
  const response = await apiClient.post('/plans', input)
  return response.data as Plan
}

export async function getPlan(id: number) {
  const response = await apiClient.get(`/plans/${id}`)
  return response.data as Plan
}

export async function updatePlan(id: number, changes: Partial<Pick<Plan, 'title' | 'start_date' | 'day_count' | 'notes'>>) {
  const response = await apiClient.patch(`/plans/${id}`, changes)
  return response.data as Plan
}

export async function deletePlan(id: number) {
  await apiClient.delete(`/plans/${id}`)
}

export async function addPlanItem(id: number, input: { kind: ItemKind; ref?: string; day?: number | null; note?: string }) {
  const response = await apiClient.post(`/plans/${id}/items`, input)
  return response.data as Plan
}

export async function updatePlanItem(id: number, itemId: number, changes: { day?: number | null; note?: string }) {
  const response = await apiClient.patch(`/plans/${id}/items/${itemId}`, changes)
  return response.data as Plan
}

export async function movePlanItem(id: number, itemId: number, direction: 'up' | 'down') {
  const response = await apiClient.post(`/plans/${id}/items/${itemId}/move`, { direction })
  return response.data as Plan
}

export async function removePlanItem(id: number, itemId: number) {
  const response = await apiClient.delete(`/plans/${id}/items/${itemId}`)
  return response.data as Plan
}

// ---------- share links ----------

export function sharePath(token: string) {
  return `/trips/shared/${token}`
}

export function shareUrl(token: string) {
  return `${window.location.origin}${sharePath(token)}`
}

export async function sharePlan(id: number) {
  return (await apiClient.put(`/plans/${id}/share`)).data as Plan
}

export async function newShareLink(id: number) {
  return (await apiClient.post(`/plans/${id}/share/new`)).data as Plan
}

export async function stopSharingPlan(id: number) {
  return (await apiClient.delete(`/plans/${id}/share`)).data as Plan
}

export async function getSharedPlan(token: string) {
  return (await apiClient.get(`/plans/shared/${encodeURIComponent(token)}`)).data as SharedPlan
}

// ---------- copying a shared plan ----------

export type CopiedPlan = { plan: Plan; skipped: number }

/** Makes the signed-in visitor their own private, editable copy. */
export async function copySharedPlan(token: string) {
  return (await apiClient.post(`/plans/shared/${encodeURIComponent(token)}/copy`)).data as CopiedPlan
}

const COPY_NOTICE_KEY = 'yatra-plan-copied'

/** Shown once on the new plan, so the traveler knows it is theirs and what changed. */
export type CopyNotice = { planId: number; from: string; skipped: number; datesDropped: boolean }

export function saveCopyNotice(notice: CopyNotice) {
  try {
    window.sessionStorage.setItem(COPY_NOTICE_KEY, JSON.stringify(notice))
  } catch {
    // The notice is a nicety: the copy is made either way.
  }
}

export function readCopyNotice(planId: number): CopyNotice | null {
  try {
    const saved = JSON.parse(window.sessionStorage.getItem(COPY_NOTICE_KEY) ?? 'null') as CopyNotice | null
    return saved && saved.planId === planId && typeof saved.from === 'string' ? saved : null
  } catch {
    return null
  }
}

export function clearCopyNotice() {
  try {
    window.sessionStorage.removeItem(COPY_NOTICE_KEY)
  } catch {
    // Nothing to clear.
  }
}
