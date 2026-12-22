import type { BlogPostSummary } from './api'
import { coverFor, storyDate } from './media'

type BlogCardProps = {
  post: BlogPostSummary
  onOpen: () => void
  variant?: 'default' | 'feature'
}

export function KindBadge({ post }: { post: BlogPostSummary }) {
  if (post.is_sample) return <span className="blog-badge blog-badge--sample">Sample post</span>
  if (post.kind === 'guide') return <span className="blog-badge blog-badge--guide">YatraLink guide</span>
  return <span className="blog-badge blog-badge--story">Traveler story</span>
}

export function BlogCard({ post, onOpen, variant = 'default' }: BlogCardProps) {
  const cover = coverFor(post)
  const where = post.place_name ?? post.destination_name

  return (
    <article className={`blog-card blog-card--${variant}`}>
      <a
        href={`/blogs/${post.slug}`}
        className="blog-card-link"
        onClick={(event) => {
          event.preventDefault()
          onOpen()
        }}
      >
        <div className="blog-card-media">
          {cover ? (
            <img src={cover.src} alt={cover.alt} loading="lazy" decoding="async" />
          ) : (
            <div className="blog-card-placeholder" aria-hidden="true">✍️</div>
          )}
          <KindBadge post={post} />
          {post.has_video && <span className="blog-card-video" title="Includes video">▶ Video</span>}
        </div>
        <div className="blog-card-body">
          {where && <span className="blog-card-where">{where}</span>}
          <h3>{post.title}</h3>
          <p>{post.excerpt}</p>
          <div className="blog-card-meta">
            <span>{post.author ? post.author.full_name : 'YatraLink'}</span>
            <span aria-hidden="true">·</span>
            <span>{post.reading_minutes} min read</span>
            {post.published_at && (
              <>
                <span aria-hidden="true">·</span>
                <span>{storyDate(post.published_at)}</span>
              </>
            )}
          </div>
        </div>
      </a>
    </article>
  )
}

export function BlogCardSkeletons({ count = 6 }: { count?: number }) {
  return (
    <div className="blog-grid" aria-hidden="true">
      {Array.from({ length: count }, (_, index) => (
        <div key={index} className="blog-card blog-card--skeleton">
          <div className="blog-card-media" />
          <div className="blog-card-body">
            <span />
            <span />
            <span />
          </div>
        </div>
      ))}
    </div>
  )
}
