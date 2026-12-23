import { useEffect, useState } from 'react'

import { getApiErrorMessage, getApiErrorStatus } from '../../lib/api'
import { PhotoCreditLine } from '../explore/PhotoCredit'
import { TouristShell } from '../explore/TouristShell'
import { getBlogPost, listBlogPosts, type BlogPostDetail, type BlogPostSummary } from './api'
import { BlogBody } from './BlogBody'
import { summaryRepeatsBody } from './body'
import { RideDialog } from '../rides/RideDialog'
import { BlogCard, KindBadge } from './BlogCard'
import { bundledPhotos, coverFor, initials, storyDate } from './media'
import { ShareStoryButton } from './BlogsPage'
import './blogs.css'

type BlogPostPageProps = {
  slug: string
  navigate: (path: string) => void
  onRequireLogin: () => void
}

export function BlogPostPage({ slug, navigate, onRequireLogin }: BlogPostPageProps) {
  const [post, setPost] = useState<BlogPostDetail | null>(null)
  const [related, setRelated] = useState<BlogPostSummary[]>([])
  const [error, setError] = useState('')
  const [notFound, setNotFound] = useState(false)
  const [rideOpen, setRideOpen] = useState(false)

  useEffect(() => {
    let active = true
    getBlogPost(slug)
      .then((data) => {
        if (!active) return
        setPost(data)
        document.title = `${data.title} · YatraLink stories`
        if (data.destination_slug) {
          listBlogPosts({ destination: data.destination_slug, limit: 4 })
            .then((list) => active && setRelated(list.items.filter((item) => item.id !== data.id).slice(0, 3)))
            .catch(() => undefined)
        }
      })
      .catch((loadError) => {
        if (!active) return
        if (getApiErrorStatus(loadError) === 404) setNotFound(true)
        else setError(getApiErrorMessage(loadError, 'Could not load this story.'))
      })
    return () => {
      active = false
    }
  }, [slug])

  const go = (path: string) => {
    navigate(path)
    window.scrollTo({ top: 0 })
  }

  if (notFound) {
    return (
      <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="blogs">
        <div className="explore-empty explore-empty--page">
          <strong>This story isn’t available.</strong>
          <p>It may have been removed or is no longer public.</p>
          <button type="button" className="tourist-primary" onClick={() => go('/blogs')}>Browse all stories</button>
        </div>
      </TouristShell>
    )
  }

  const cover = post ? coverFor(post) : null
  const photos = post ? bundledPhotos(post) : []
  const galleryPhotos = cover?.type === 'photo' ? photos.slice(1) : photos
  const uploads = post ? post.media.filter((item) => !(cover?.type === 'upload' && item.id === cover.media.id)) : []

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="blogs">
      <nav className="explore-breadcrumb" aria-label="Breadcrumb">
        <button type="button" onClick={() => go('/blogs')}>Stories</button>
        <span aria-hidden="true">/</span>
        <span>{post?.title ?? (error || notFound ? 'Not available' : '…')}</span>
      </nav>

      {error && <p className="explore-error" role="alert">{error}</p>}
      {!post && !error && <div className="blog-hero blog-hero--loading" />}

      {post && (
        <article className="blog-article">
          <header className="blog-hero">
            {cover && <img className="blog-hero-image" src={cover.src} alt={cover.alt} />}
            <div className="blog-hero-shade" />
            <div className="blog-hero-text">
              <KindBadge post={post} />
              <h1>{post.title}</h1>
              <div className="blog-hero-meta">
                <span>{post.author ? `By ${post.author.full_name}` : 'By the YatraLink team'}</span>
                {post.published_at && <span>{storyDate(post.published_at)}</span>}
                <span>{post.reading_minutes} min read</span>
                {post.destination_name && <span>📍 {post.place_name ?? post.destination_name}</span>}
              </div>
            </div>
            {cover?.type === 'photo' && <PhotoCreditLine photo={cover.photo} className="photo-credit--on-dark blog-hero-credit" />}
          </header>

          {post.is_sample && (
            <p className="blog-sample-note" role="note">
              This is a sample post created to test YatraLink. It is not a real traveler’s experience.
            </p>
          )}

          <div className="blog-article-layout">
            <div className="blog-article-main">
              {!summaryRepeatsBody(post.excerpt, post.body) && <p className="blog-lede">{post.excerpt}</p>}
              <BlogBody body={post.body} />

              {(galleryPhotos.length > 0 || uploads.length > 0) && (
                <section className="blog-gallery" aria-label="Photos and videos">
                  <h2>Photos{uploads.some((item) => item.kind === 'video') ? ' and videos' : ''}</h2>
                  <div className="blog-gallery-grid">
                    {uploads.map((item) => (
                      <figure key={item.id} className={item.kind === 'video' ? 'blog-gallery-item blog-gallery-item--video' : 'blog-gallery-item'}>
                        {item.kind === 'video' ? (
                          <video src={item.url} controls preload="metadata" playsInline />
                        ) : (
                          <a href={item.url} target="_blank" rel="noopener noreferrer">
                            <img src={item.url} alt={item.caption ?? `Photo from ${post.title}`} loading="lazy" decoding="async" />
                          </a>
                        )}
                        {item.caption && <figcaption>{item.caption}</figcaption>}
                      </figure>
                    ))}
                    {galleryPhotos.map((photo) => (
                      <figure key={photo.key} className="blog-gallery-item">
                        <img src={photo.src} alt={photo.caption} loading="lazy" decoding="async" />
                        <figcaption>
                          <PhotoCreditLine photo={photo} className="blog-gallery-credit" />
                        </figcaption>
                      </figure>
                    ))}
                  </div>
                </section>
              )}

              {post.kind === 'guide' && (
                <p className="blog-guidance">
                  General guidance only. Check current conditions, permits and entry fees before you travel.
                </p>
              )}
            </div>

            <aside className="blog-aside">
              {post.author ? (
                <div className="blog-author-card">
                  <span className="blog-author-avatar" aria-hidden="true">{initials(post.author.full_name)}</span>
                  <div>
                    <span className="blog-aside-label">Written by</span>
                    <strong>{post.author.full_name}</strong>
                    {post.author.home_base && <small>{post.author.home_base}</small>}
                  </div>
                  {post.author.bio && <p>{post.author.bio}</p>}
                  <button type="button" className="tourist-link-button" onClick={() => go(`/blogs/authors/${post.author!.id}`)}>
                    More stories by {post.author.full_name.split(' ')[0]} →
                  </button>
                </div>
              ) : (
                <div className="blog-author-card">
                  <span className="blog-author-avatar blog-author-avatar--brand" aria-hidden="true">Y</span>
                  <div>
                    <span className="blog-aside-label">Written by</span>
                    <strong>The YatraLink team</strong>
                    <small>Must-visit place guide</small>
                  </div>
                </div>
              )}

              {post.destination_slug && (
                <div className="blog-plan-card">
                  <span className="blog-aside-label">Plan your visit</span>
                  <strong>{post.destination_name}</strong>
                  <p>See the map, places to visit and local guides who cover {post.destination_name}.</p>
                  <button
                    type="button"
                    className="tourist-primary tourist-primary--block"
                    onClick={() => go(`/explore/${post.destination_slug}${post.place_slug ? `#${post.place_slug}` : ''}`)}
                  >
                    Explore {post.destination_name}
                  </button>
                  <button type="button" className="tourist-secondary ride-trigger blog-ride-button" onClick={() => setRideOpen(true)}>
                    <span aria-hidden="true">🏍️</span> Get a ride there
                  </button>
                </div>
              )}

              <div className="blog-plan-card blog-plan-card--quiet">
                <span className="blog-aside-label">Been to Nepal?</span>
                <p>Share your own trip with photos and videos.</p>
                <ShareStoryButton navigate={go} className="tourist-secondary" />
              </div>
            </aside>
          </div>

          {related.length > 0 && (
            <section className="blog-related">
              <h2>More from {post.destination_name}</h2>
              <div className="blog-grid">
                {related.map((item) => (
                  <BlogCard key={item.id} post={item} onOpen={() => go(`/blogs/${item.slug}`)} />
                ))}
              </div>
            </section>
          )}
        </article>
      )}
      {rideOpen && post?.destination_slug && (
        <RideDialog destinationSlug={post.destination_slug} placeSlug={post.place_slug} onClose={() => setRideOpen(false)} />
      )}
    </TouristShell>
  )
}
