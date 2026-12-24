import { apiClient } from '../../lib/api'

export type StoryComment = {
  id: number
  body: string | null
  removed: boolean
  author: { name: string; label: string | null } | null
  created_at: string
  can_remove: boolean
  replies: StoryComment[]
}

export type StoryEngagement = {
  like_count: number
  liked_by_me: boolean
  comment_count: number
  comments: StoryComment[]
}

const base = (slug: string) => `/blogs/posts/${encodeURIComponent(slug)}`

export async function getEngagement(slug: string) {
  const { data } = await apiClient.get<StoryEngagement>(`${base(slug)}/engagement`)
  return data
}

export async function setLiked(slug: string, liked: boolean) {
  const { data } = liked
    ? await apiClient.put<StoryEngagement>(`${base(slug)}/like`)
    : await apiClient.delete<StoryEngagement>(`${base(slug)}/like`)
  return data
}

export async function postComment(slug: string, body: string, parentId: number | null = null) {
  const { data } = await apiClient.post<StoryEngagement>(`${base(slug)}/comments`, { body, parent_id: parentId })
  return data
}

export async function removeComment(commentId: number) {
  await apiClient.delete(`/blogs/comments/${commentId}`)
}
