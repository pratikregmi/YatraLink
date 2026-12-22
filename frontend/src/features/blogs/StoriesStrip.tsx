import { useEffect, useState } from 'react'

import { listBlogPosts, type BlogPostSummary } from './api'
import { BlogCard } from './BlogCard'
import './blogs.css'

type StoriesStripProps = {
  navigate: (path: string) => void
  /** Only stories about this destination. Leave empty for the latest from everywhere. */
  destination?: string
  title: string
  subtitle?: string
  limit?: number
  className?: string
}

/** A short row of story cards with a link to all stories. Renders nothing when there are none. */
export function StoriesStrip({ navigate, destination, title, subtitle, limit = 3, className = '' }: StoriesStripProps) {
  const [posts, setPosts] = useState<BlogPostSummary[] | null>(null)
  const [total, setTotal] = useState(0)

  useEffect(() => {
    let active = true
    listBlogPosts({ destination, limit })
      .then((data) => {
        if (!active) return
        setPosts(data.items)
        setTotal(data.total)
      })
      .catch(() => active && setPosts([]))
    return () => {
      active = false
    }
  }, [destination, limit])

  if (!posts || posts.length === 0) return null

  const go = (path: string) => {
    navigate(path)
    window.scrollTo({ top: 0 })
  }

  return (
    <section className={`stories-strip ${className}`.trim()}>
      <div className="stories-strip-head">
        <div>
          <span className="explore-eyebrow">Stories</span>
          <h2>{title}</h2>
          {subtitle && <p>{subtitle}</p>}
        </div>
        <button
          type="button"
          className="tourist-link-button"
          onClick={() => go(destination ? `/blogs?destination=${destination}` : '/blogs')}
        >
          {total > posts.length ? `All ${total} stories →` : 'All stories →'}
        </button>
      </div>
      <div className="blog-grid">
        {posts.map((post) => (
          <BlogCard key={post.id} post={post} onOpen={() => go(`/blogs/${post.slug}`)} />
        ))}
      </div>
    </section>
  )
}
