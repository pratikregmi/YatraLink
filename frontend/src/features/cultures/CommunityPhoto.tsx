import { photoByKey } from '../explore/photos'
import type { Community } from './api'

/** The community's credited photo, or a calm placeholder when there is no free photo yet. */
export function CommunityPhoto({ community, className = '', eager = false }: { community: Community; className?: string; eager?: boolean }) {
  const photo = community.photo ? photoByKey(community.photo) : undefined
  if (!photo) {
    return (
      <div className={`culture-photo culture-photo--empty culture-photo--${community.zone} ${className}`.trim()} role="img" aria-label={`${community.name} community`}>
        <span aria-hidden="true">{community.self_name.charAt(0)}</span>
      </div>
    )
  }
  return (
    <img
      className={`culture-photo ${className}`.trim()}
      src={photo.src}
      alt={photo.caption}
      loading={eager ? 'eager' : 'lazy'}
      decoding="async"
    />
  )
}
