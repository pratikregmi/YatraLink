import { apiClient, type ProviderCategory, type UserRole } from '../../lib/api'
import type { Booking } from '../explore/api'
import type { Verification, VerificationStatus } from '../guide/api'
import type { Vehicle } from '../rentals/api'

export type ProviderStatus = 'pending' | 'approved' | 'rejected' | 'suspended'

export type AdminOverview = {
  users_by_role: Record<string, number>
  unverified_emails: number
  providers_by_status: Record<string, number>
  pending_verifications: number
  bookings_by_status: Record<string, number>
  reviews_total: number
  reviews_hidden: number
  vehicles_total: number
  vehicles_listed: number
  vehicles_hidden_by_admin: number
  rentals_by_status: Record<string, number>
  story_likes: number
  story_comments: number
  story_comments_removed: number
}

export type AdminProvider = {
  id: number
  user_id: number
  full_name: string
  email: string
  email_verified: boolean
  category: ProviderCategory
  bio: string
  years_experience: number
  daily_rate: string | null
  languages: string[]
  destinations: string[]
  status: ProviderStatus
  profile_complete: boolean
  trust_level: string
  created_at: string | null
  verifications: Verification[]
}

export type AdminUser = {
  id: number
  full_name: string
  email: string
  role: UserRole
  is_active: boolean
  consent_at: string | null
  email_verified_at: string | null
}

export type AdminReview = {
  id: number
  booking_id: number
  provider_id: number
  provider_name: string
  tourist_name: string
  rating: number
  comment: string | null
  is_hidden: boolean
  created_at: string
}

export async function getOverview() {
  return (await apiClient.get('/admin/overview')).data as AdminOverview
}

export async function listAdminProviders(status?: ProviderStatus) {
  return (await apiClient.get('/admin/providers', { params: status ? { status } : undefined })).data as AdminProvider[]
}

export async function reviewProvider(id: number, status: ProviderStatus) {
  return (await apiClient.patch(`/admin/providers/${id}/review`, { status })).data as { status: ProviderStatus }
}

export async function reviewVerification(providerId: number, verificationId: number, status: VerificationStatus, reason?: string) {
  return (
    await apiClient.patch(`/admin/providers/${providerId}/verifications/${verificationId}/review`, {
      status,
      reason: reason?.trim() || null,
    })
  ).data as Verification
}

export async function listAdminUsers() {
  return (await apiClient.get('/admin/users')).data as AdminUser[]
}

export async function setUserActive(id: number, is_active: boolean) {
  return (await apiClient.patch(`/admin/users/${id}/status`, { is_active })).data as AdminUser
}

export async function listAdminReviews() {
  return (await apiClient.get('/admin/reviews')).data as AdminReview[]
}

export async function setReviewHidden(id: number, hidden: boolean) {
  return (await apiClient.patch(`/admin/reviews/${id}/${hidden ? 'hide' : 'show'}`)).data
}

// ---------- blogs ----------

export type BloggerStatus = 'pending' | 'approved' | 'rejected' | 'suspended'

export type AdminBlogger = {
  user_id: number
  full_name: string
  email: string
  email_verified: boolean
  is_active: boolean
  is_sample: boolean
  status: BloggerStatus
  bio: string | null
  home_base: string | null
  created_at: string
  reviewed_at: string | null
  published_count: number
  draft_count: number
}

export type AdminBlogPost = {
  id: number
  slug: string
  kind: 'story' | 'guide'
  title: string
  excerpt: string
  destination_name: string | null
  place_name: string | null
  author: { id: number; full_name: string; writer_type: 'storyteller' | 'traveler' | 'local_guide' } | null
  author_email: string | null
  author_status: BloggerStatus | null
  has_video: boolean
  photo_count: number
  is_sample: boolean
  is_hidden: boolean
  published_at: string | null
}

export type BlogAdminSummary = {
  bloggers_by_status: Record<string, number>
  published_posts: number
  hidden_posts: number
  guide_posts: number
  waiting_posts: number
}

/** A traveler's or local guide's story waiting for an admin before it can go live. */
export type StoryForReview = AdminBlogPost & {
  status: 'pending'
  body: string
  media: Array<{ id: number; kind: 'image' | 'video'; url: string; caption: string | null; is_cover: boolean }>
  submitted_at: string | null
  /** True when this is an edit of a story that was live before. */
  was_published_before: boolean
}

export async function getBlogSummary() {
  return (await apiClient.get('/admin/blogs/summary')).data as BlogAdminSummary
}

export async function listAdminBloggers(status?: BloggerStatus) {
  return (await apiClient.get('/admin/blogs/bloggers', { params: status ? { status } : undefined })).data as AdminBlogger[]
}

export async function reviewBlogger(userId: number, status: BloggerStatus) {
  return (await apiClient.patch(`/admin/blogs/bloggers/${userId}`, { status })).data as AdminBlogger
}

export async function listAdminBlogPosts() {
  return (await apiClient.get('/admin/blogs/posts')).data as AdminBlogPost[]
}

export async function listStoriesForReview() {
  return (await apiClient.get('/admin/blogs/review')).data as StoryForReview[]
}

export async function reviewStory(postId: number, decision: 'approve' | 'reject', note: string | null) {
  return (await apiClient.post(`/admin/blogs/posts/${postId}/review`, { decision, note })).data as AdminBlogPost
}

export async function setBlogPostHidden(postId: number, hidden: boolean) {
  return (await apiClient.patch(`/admin/blogs/posts/${postId}/visibility`, { hidden })).data as AdminBlogPost
}

// ---------- rentals ----------

export type AdminVehicle = Vehicle & {
  is_active: boolean
  hidden_by_admin: boolean
  owner_email: string
  owner_status: ProviderStatus
  created_at: string | null
}

export async function listAdminVehicles() {
  return (await apiClient.get('/admin/rentals/vehicles')).data as AdminVehicle[]
}

export async function setVehicleHidden(id: number, hidden: boolean) {
  return (await apiClient.patch(`/admin/rentals/vehicles/${id}/visibility`, { hidden })).data as AdminVehicle
}

// ---------- story comments ----------

export type AdminComment = {
  id: number
  body: string | null
  removed: boolean
  removed_at: string | null
  is_reply: boolean
  author_name: string
  author_email: string
  author_role: UserRole
  story_title: string
  story_slug: string
  created_at: string
}

export async function listAdminComments(removed?: boolean) {
  return (await apiClient.get('/admin/stories/comments', { params: removed === undefined ? undefined : { removed } })).data as AdminComment[]
}

export async function removeAdminComment(id: number) {
  await apiClient.delete(`/blogs/comments/${id}`)
}

// ---------- bookings and activity ----------

export async function listAllBookings() {
  return (await apiClient.get('/bookings')).data as Booking[]
}

export type AuditEntry = {
  id: number
  actor_user_id: number
  actor_name: string | null
  action: string
  target_user_id: number | null
  target_name: string | null
  details: string | null
  created_at: string
}

export async function listAuditLogs() {
  return (await apiClient.get('/admin/audit-logs')).data as AuditEntry[]
}
