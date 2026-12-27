import { useEffect, useRef, useState, type FormEvent } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { listDestinations, type DestinationSummary } from '../explore/api'
import { TouristShell } from '../explore/TouristShell'
import { canWriteStories, listBlogPosts, PAGE_SIZE, type BlogPostKind, type BlogPostSummary } from './api'
import { BlogCard, BlogCardSkeletons } from './BlogCard'
import './blogs.css'

type BlogsPageProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

type Filters = { kind: BlogPostKind | ''; destination: string; q: string }

const KIND_TABS: Array<[BlogPostKind | '', string]> = [
  ['', 'All'],
  ['guide', 'Must-visit guides'],
  ['story', 'Traveler stories'],
]

function readFilters(): Filters {
  const params = new URLSearchParams(window.location.search)
  const kind = params.get('kind')
  return {
    kind: kind === 'guide' || kind === 'story' ? kind : '',
    destination: params.get('destination') ?? '',
    q: params.get('q') ?? '',
  }
}

function writeFilters(filters: Filters) {
  const params = new URLSearchParams()
  if (filters.kind) params.set('kind', filters.kind)
  if (filters.destination) params.set('destination', filters.destination)
  if (filters.q.trim()) params.set('q', filters.q.trim())
  const query = params.toString()
  window.history.replaceState({}, '', `/blogs${query ? `?${query}` : ''}`)
}

export function ShareStoryButton({ navigate, className = 'tourist-primary' }: { navigate: (path: string) => void; className?: string }) {
  const { user } = useAuth()
  if (user && !canWriteStories(user.role)) return null
  return (
    <button
      type="button"
      className={className}
      onClick={() => navigate(user ? '/blogger/new' : '/blogger')}
    >
      {user ? 'Write a story' : 'Share your story'}
    </button>
  )
}

export function BlogsPage({ navigate, onRequireLogin }: BlogsPageProps) {
  const [filters, setFilters] = useState<Filters>(readFilters)
  const [searchText, setSearchText] = useState(filters.q)
  const [destinations, setDestinations] = useState<DestinationSummary[]>([])
  const [posts, setPosts] = useState<BlogPostSummary[] | null>(null)
  const [total, setTotal] = useState(0)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState('')
  const requestId = useRef(0)

  useEffect(() => {
    document.title = 'Stories from Nepal · YatraOne'
    listDestinations().then(setDestinations).catch(() => undefined)
  }, [])

  useEffect(() => {
    const id = ++requestId.current
    writeFilters(filters)
    listBlogPosts({ kind: filters.kind || undefined, destination: filters.destination || undefined, q: filters.q })
      .then((data) => {
        if (id !== requestId.current) return
        setPosts(data.items)
        setTotal(data.total)
        setError('')
      })
      .catch((loadError) => {
        if (id === requestId.current) setError(getApiErrorMessage(loadError, 'Could not load stories.'))
      })
  }, [filters])

  const update = (next: Partial<Filters>) => {
    setPosts(null)
    setFilters((current) => ({ ...current, ...next }))
  }

  const submitSearch = (event: FormEvent) => {
    event.preventDefault()
    update({ q: searchText })
  }

  const loadMore = async () => {
    if (!posts) return
    setLoadingMore(true)
    try {
      const data = await listBlogPosts({
        kind: filters.kind || undefined,
        destination: filters.destination || undefined,
        q: filters.q,
        offset: posts.length,
      })
      setPosts([...posts, ...data.items])
      setTotal(data.total)
    } catch (loadError) {
      setError(getApiErrorMessage(loadError, 'Could not load more stories.'))
    } finally {
      setLoadingMore(false)
    }
  }

  const open = (post: BlogPostSummary) => {
    navigate(`/blogs/${post.slug}`)
    window.scrollTo({ top: 0 })
  }

  const hasFilters = Boolean(filters.kind || filters.destination || filters.q)
  const [featured, ...rest] = posts ?? []
  const showFeatured = !hasFilters && featured

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="blogs">
      <section className="blogs-hero">
        <div>
          <span className="explore-eyebrow">Stories from Nepal</span>
          <h1>Places to see, and the people who saw them</h1>
          <p>
            Must-visit guides from YatraOne, and real stories, photos and videos shared by travelers who have been there.
          </p>
        </div>
        <ShareStoryButton navigate={navigate} />
      </section>

      <div className="blogs-toolbar">
        <div className="blogs-tabs" role="tablist" aria-label="Story type">
          {KIND_TABS.map(([value, label]) => (
            <button
              key={label}
              type="button"
              role="tab"
              aria-selected={filters.kind === value}
              className={filters.kind === value ? 'is-active' : ''}
              onClick={() => update({ kind: value })}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="blogs-filters">
          <label className="blogs-select">
            <span className="auth-visually-hidden">Destination</span>
            <select value={filters.destination} onChange={(event) => update({ destination: event.target.value })}>
              <option value="">All destinations</option>
              {destinations.map((destination) => (
                <option key={destination.slug} value={destination.slug}>{destination.name}</option>
              ))}
            </select>
          </label>
          <form className="blogs-search" role="search" onSubmit={submitSearch}>
            <input
              type="search"
              value={searchText}
              placeholder="Search stories"
              aria-label="Search stories"
              onChange={(event) => {
                setSearchText(event.target.value)
                if (!event.target.value && filters.q) update({ q: '' })
              }}
            />
            <button type="submit" aria-label="Search">⌕</button>
          </form>
        </div>
      </div>

      {error && <p className="explore-error" role="alert">{error}</p>}
      {!posts && !error && <BlogCardSkeletons />}

      {posts && posts.length === 0 && (
        <div className="explore-empty blogs-empty">
          <strong>{hasFilters ? 'No stories match these filters.' : 'No stories yet.'}</strong>
          <p>
            {hasFilters
              ? 'Try another destination or clear the search.'
              : 'Travelers, local guides and storytellers can share their trips here. Be one of the first.'}
          </p>
          {hasFilters ? (
            <button
              type="button"
              className="explore-chip"
              onClick={() => {
                setSearchText('')
                update({ kind: '', destination: '', q: '' })
              }}
            >
              Clear filters
            </button>
          ) : (
            <ShareStoryButton navigate={navigate} />
          )}
        </div>
      )}

      {posts && posts.length > 0 && (
        <>
          {showFeatured && <BlogCard post={featured} variant="feature" onOpen={() => open(featured)} />}
          <div className="blog-grid">
            {(showFeatured ? rest : posts).map((post) => (
              <BlogCard key={post.id} post={post} onOpen={() => open(post)} />
            ))}
          </div>
          {posts.length < total && (
            <div className="blogs-more">
              <button type="button" className="tourist-secondary" onClick={() => void loadMore()} disabled={loadingMore}>
                {loadingMore ? 'Loading…' : `Show more stories (${total - posts.length} left)`}
              </button>
            </div>
          )}
          {posts.length >= total && total > PAGE_SIZE && <p className="blogs-end">You’ve reached the end.</p>}
        </>
      )}
    </TouristShell>
  )
}
