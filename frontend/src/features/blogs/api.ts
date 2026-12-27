import { apiClient } from '../../lib/api'

export type BlogPostKind = 'story' | 'guide'
export type BlogPostStatus = 'draft' | 'pending' | 'published' | 'rejected'
export type BloggerStatus = 'pending' | 'approved' | 'rejected' | 'suspended'
/** Who wrote a story. Describes the account type only, never verification. */
export type WriterType = 'storyteller' | 'traveler' | 'local_guide'

export const WRITER_LABEL: Record<WriterType, string> = {
  storyteller: 'Storyteller',
  traveler: 'Traveler',
  local_guide: 'Local guide',
}

/** Travelers and local guides can write; an admin reviews each story before it goes live. */
const REVIEWED_ROLES = ['TOURIST', 'LOCAL_GUIDE', 'PROVIDER']

export function storyNeedsReview(role: string | undefined) {
  return Boolean(role && REVIEWED_ROLES.includes(role))
}

export function canWriteStories(role: string | undefined) {
  return role === 'BLOGGER' || storyNeedsReview(role)
}

const SENT_KEY = 'yatra-story-sent'

export function saveSentNotice(title: string) {
  window.sessionStorage.setItem(SENT_KEY, title)
}

export function takeSentNotice() {
  const title = window.sessionStorage.getItem(SENT_KEY)
  window.sessionStorage.removeItem(SENT_KEY)
  return title
}

export type BlogMedia = {
  id: number
  kind: 'image' | 'video'
  url: string
  content_type: string
  size_bytes: number
  caption: string | null
  is_cover: boolean
  attached: boolean
}

export type BlogAuthor = {
  id: number
  full_name: string
  home_base: string | null
  bio: string | null
  writer_type: WriterType
}

export type BlogPostSummary = {
  id: number
  slug: string
  kind: BlogPostKind
  title: string
  excerpt: string
  destination_slug: string | null
  destination_name: string | null
  place_slug: string | null
  place_name: string | null
  author: BlogAuthor | null
  /** Credited photos bundled with the site (keys into the explore photo set), cover first. */
  photo_assets: string[]
  cover_media: BlogMedia | null
  has_video: boolean
  photo_count: number
  reading_minutes: number
  is_sample: boolean
  published_at: string | null
}

export type BlogPostDetail = BlogPostSummary & {
  body: string
  media: BlogMedia[]
}

export type MyBlogPost = BlogPostDetail & {
  status: BlogPostStatus
  is_hidden: boolean
  created_at: string
  updated_at: string
  needs_review: boolean
  submitted_at: string | null
  reviewed_at: string | null
  /** The admin's note when a story was sent back for changes. */
  review_note: string | null
}

export type BloggerProfile = {
  user_id: number
  full_name: string
  status: BloggerStatus
  bio: string | null
  home_base: string | null
  created_at: string
  reviewed_at: string | null
  published_count: number
}

export type PublicBlogger = {
  id: number
  full_name: string
  writer_type: WriterType
  bio: string | null
  home_base: string | null
  joined_at: string
  posts: BlogPostSummary[]
}

export type BlogPostInput = {
  title: string
  excerpt?: string | null
  body: string
  destination_slug: string | null
  place_slug: string | null
  media_ids: number[]
  cover_media_id: number | null
  publish: boolean
}

export const PAGE_SIZE = 12

// ---------- public ----------

export async function listBlogPosts(filters: {
  destination?: string
  kind?: BlogPostKind
  q?: string
  limit?: number
  offset?: number
}) {
  const params: Record<string, string | number> = { limit: filters.limit ?? PAGE_SIZE, offset: filters.offset ?? 0 }
  if (filters.destination) params.destination = filters.destination
  if (filters.kind) params.kind = filters.kind
  if (filters.q?.trim()) params.q = filters.q.trim()
  const response = await apiClient.get('/blogs', { params })
  return response.data as { items: BlogPostSummary[]; total: number }
}

export async function getBlogPost(slug: string) {
  const response = await apiClient.get(`/blogs/posts/${encodeURIComponent(slug)}`)
  return response.data as BlogPostDetail
}

export async function getBlogAuthor(userId: number) {
  const response = await apiClient.get(`/blogs/authors/${userId}`)
  return response.data as PublicBlogger
}

// ---------- storyteller ----------

export async function getMyBloggerProfile() {
  return (await apiClient.get('/blogs/me/profile')).data as BloggerProfile
}

export async function updateMyBloggerProfile(payload: { bio: string | null; home_base: string | null }) {
  return (await apiClient.patch('/blogs/me/profile', payload)).data as BloggerProfile
}

export async function listMyPosts() {
  return (await apiClient.get('/blogs/me/posts')).data as MyBlogPost[]
}

export async function getMyPost(id: number) {
  return (await apiClient.get(`/blogs/me/posts/${id}`)).data as MyBlogPost
}

export async function createMyPost(payload: BlogPostInput) {
  return (await apiClient.post('/blogs/me/posts', payload)).data as MyBlogPost
}

export async function updateMyPost(id: number, payload: BlogPostInput) {
  return (await apiClient.put(`/blogs/me/posts/${id}`, payload)).data as MyBlogPost
}

export async function deleteMyPost(id: number) {
  await apiClient.delete(`/blogs/me/posts/${id}`)
}

export async function uploadMedia(file: File, onProgress?: (fraction: number) => void) {
  const form = new FormData()
  form.append('file', file)
  const response = await apiClient.post('/blogs/me/media', form, {
    // Let the browser set the multipart boundary; videos can take a while to send.
    headers: { 'Content-Type': 'multipart/form-data' },
    timeout: 0,
    onUploadProgress: (event) => {
      if (onProgress && event.total) onProgress(event.loaded / event.total)
    },
  })
  return response.data as BlogMedia
}

export async function deleteMedia(id: number) {
  await apiClient.delete(`/blogs/me/media/${id}`)
}
