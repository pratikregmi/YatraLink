import { useEffect, useState } from 'react'

import { getApiErrorMessage, getApiErrorStatus } from '../../lib/api'
import { TouristShell } from '../explore/TouristShell'
import { getBlogAuthor, WRITER_LABEL, type PublicBlogger } from './api'
import { BlogCard, BlogCardSkeletons } from './BlogCard'
import { initials, storyDate } from './media'
import './blogs.css'

type BlogAuthorPageProps = {
  userId: number
  navigate: (path: string) => void
  onRequireLogin: () => void
}

export function BlogAuthorPage({ userId, navigate, onRequireLogin }: BlogAuthorPageProps) {
  const [author, setAuthor] = useState<PublicBlogger | null>(null)
  const [error, setError] = useState('')
  const [notFound, setNotFound] = useState(false)

  useEffect(() => {
    let active = true
    getBlogAuthor(userId)
      .then((data) => {
        if (!active) return
        setAuthor(data)
        document.title = `${data.full_name} · YatraOne stories`
      })
      .catch((loadError) => {
        if (!active) return
        if (getApiErrorStatus(loadError) === 404) setNotFound(true)
        else setError(getApiErrorMessage(loadError, 'Could not load this storyteller.'))
      })
    return () => {
      active = false
    }
  }, [userId])

  const go = (path: string) => {
    navigate(path)
    window.scrollTo({ top: 0 })
  }

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="blogs">
      <nav className="explore-breadcrumb" aria-label="Breadcrumb">
        <button type="button" onClick={() => go('/blogs')}>Stories</button>
        <span aria-hidden="true">/</span>
        <span>{author?.full_name ?? (error || notFound ? 'Not available' : '…')}</span>
      </nav>

      {notFound && (
        <div className="explore-empty explore-empty--page">
          <strong>This storyteller isn’t available.</strong>
          <button type="button" className="tourist-primary" onClick={() => go('/blogs')}>Browse all stories</button>
        </div>
      )}
      {error && <p className="explore-error" role="alert">{error}</p>}
      {!author && !error && !notFound && <BlogCardSkeletons count={3} />}

      {author && (
        <>
          <section className="blog-author-hero">
            <span className="blog-author-avatar blog-author-avatar--large" aria-hidden="true">{initials(author.full_name)}</span>
            <div>
              <span className="explore-eyebrow">{WRITER_LABEL[author.writer_type]}</span>
              <h1>{author.full_name}</h1>
              <p className="blog-author-meta">
                {author.home_base && <span>{author.home_base}</span>}
                <span>On YatraOne since {storyDate(author.joined_at)}</span>
                <span>{author.posts.length} {author.posts.length === 1 ? 'story' : 'stories'}</span>
              </p>
              {author.bio && <p className="blog-author-bio">{author.bio}</p>}
            </div>
          </section>

          {author.posts.length === 0 ? (
            <div className="explore-empty">
              <strong>No published stories yet.</strong>
            </div>
          ) : (
            <div className="blog-grid">
              {author.posts.map((post) => (
                <BlogCard key={post.id} post={post} onOpen={() => go(`/blogs/${post.slug}`)} />
              ))}
            </div>
          )}
        </>
      )}
    </TouristShell>
  )
}
