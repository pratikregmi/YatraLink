import { photoByKey, type Photo } from '../explore/photos'
import type { BlogMedia, BlogPostSummary } from './api'

export type CoverImage =
  | { type: 'photo'; src: string; alt: string; photo: Photo }
  | { type: 'upload'; src: string; alt: string; media: BlogMedia }

/** The cover for a story: its chosen upload, else its first bundled photo. */
export function coverFor(post: BlogPostSummary): CoverImage | null {
  if (post.cover_media) {
    return { type: 'upload', src: post.cover_media.url, alt: post.cover_media.caption ?? post.title, media: post.cover_media }
  }
  for (const key of post.photo_assets) {
    const photo = photoByKey(key)
    if (photo) return { type: 'photo', src: photo.src, alt: photo.caption, photo }
  }
  return null
}

export function bundledPhotos(post: BlogPostSummary): Photo[] {
  return post.photo_assets.flatMap((key) => {
    const photo = photoByKey(key)
    return photo ? [photo] : []
  })
}

export function formatBytes(bytes: number) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function storyDate(iso: string | null) {
  if (!iso) return ''
  return new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'long', year: 'numeric' })
}

export function initials(name: string) {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  const letters = parts.length > 1 ? parts[0][0] + parts[parts.length - 1][0] : (parts[0] ?? '?').slice(0, 2)
  return letters.toUpperCase()
}
