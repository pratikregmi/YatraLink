import { useEffect, useRef, useState, type DragEvent } from 'react'

import { getApiErrorMessage, getApiErrorStatus } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { getDestination, listDestinations, type DestinationSummary, type Place } from '../explore/api'
import { TouristShell } from '../explore/TouristShell'
import {
  canWriteStories,
  createMyPost,
  deleteMedia,
  getMyBloggerProfile,
  getMyPost,
  saveSentNotice,
  storyNeedsReview,
  updateMyPost,
  uploadMedia,
  type BlogMedia,
  type MyBlogPost,
} from './api'
import { BlogBody } from './BlogBody'
import { formatBytes } from './media'
import '../guide/guide.css'
import './blogs.css'

type BlogEditorProps = {
  postId: number | null
  navigate: (path: string) => void
  onRequireLogin: () => void
}

type Upload = { key: string; name: string; progress: number; error?: string }

const IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp']
const VIDEO_TYPES = ['video/mp4', 'video/quicktime', 'video/webm']
const MAX_IMAGE_MB = 8
const MAX_VIDEO_MB = 50
const MAX_MEDIA = 20
const MIN_BODY = 40

function precheck(file: File): string | null {
  const isImage = IMAGE_TYPES.includes(file.type)
  const isVideo = VIDEO_TYPES.includes(file.type)
  if (!isImage && !isVideo) return 'Only JPEG, PNG or WebP photos and MP4, MOV or WebM videos can be added.'
  const limit = (isImage ? MAX_IMAGE_MB : MAX_VIDEO_MB) * 1024 * 1024
  if (file.size > limit) return `${isImage ? 'Photos' : 'Videos'} can be at most ${isImage ? MAX_IMAGE_MB : MAX_VIDEO_MB} MB.`
  return null
}

export function BlogEditor({ postId, navigate, onRequireLogin }: BlogEditorProps) {
  const { user } = useAuth()
  const [loaded, setLoaded] = useState(false)
  const [blocked, setBlocked] = useState('')
  const [existing, setExisting] = useState<MyBlogPost | null>(null)
  const [destinations, setDestinations] = useState<DestinationSummary[]>([])
  const [placeList, setPlaceList] = useState<{ destination: string; places: Place[] }>({ destination: '', places: [] })
  const [title, setTitle] = useState('')
  const [destination, setDestination] = useState('')
  const [place, setPlace] = useState('')
  const [excerpt, setExcerpt] = useState('')
  const [body, setBody] = useState('')
  const [media, setMedia] = useState<BlogMedia[]>([])
  const [coverId, setCoverId] = useState<number | null>(null)
  const [uploads, setUploads] = useState<Upload[]>([])
  const [dragging, setDragging] = useState(false)
  const [preview, setPreview] = useState(false)
  const [saving, setSaving] = useState<'draft' | 'publish' | null>(null)
  const [error, setError] = useState('')
  const [touched, setTouched] = useState(false)
  const fileInput = useRef<HTMLInputElement>(null)
  const canWrite = canWriteStories(user?.role)
  // Travelers and local guides send stories to an admin; storytellers publish directly.
  const reviewed = storyNeedsReview(user?.role)

  useEffect(() => {
    document.title = `${postId ? 'Edit story' : 'Write a story'} · YatraOne`
    if (!canWrite) return
    let active = true
    listDestinations().then((data) => active && setDestinations(data)).catch(() => undefined)
    const load = async () => {
      try {
        if (!reviewed) {
          const profile = await getMyBloggerProfile()
          if (profile.status !== 'approved') {
            if (active) setBlocked('Your storyteller account needs admin approval before you can write.')
            return
          }
        }
        if (postId) {
          const post = await getMyPost(postId)
          if (!active) return
          setExisting(post)
          setTitle(post.title)
          setDestination(post.destination_slug ?? '')
          setPlace(post.place_slug ?? '')
          setExcerpt(post.excerpt)
          setBody(post.body)
          setMedia(post.media)
          setCoverId(post.media.find((item) => item.is_cover)?.id ?? null)
        }
      } catch (loadError) {
        if (!active) return
        setBlocked(getApiErrorStatus(loadError) === 404 ? 'This story could not be found.' : getApiErrorMessage(loadError, 'Could not open the editor.'))
      } finally {
        if (active) setLoaded(true)
      }
    }
    void load()
    return () => {
      active = false
    }
  }, [postId, canWrite, reviewed])

  useEffect(() => {
    if (!destination) return
    let active = true
    getDestination(destination)
      .then((data) => active && setPlaceList({ destination, places: data.places }))
      .catch(() => active && setPlaceList({ destination, places: [] }))
    return () => {
      active = false
    }
  }, [destination])

  // Places belong to the selected destination; ignore a list fetched for an earlier choice.
  const places = placeList.destination === destination ? placeList.places : []

  if (!user || !canWrite) {
    return (
      <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="blogger">
        <div className="explore-empty explore-empty--page">
          <strong>{user ? 'Stories are written from traveler, local guide or storyteller accounts' : 'Log in to write a story'}</strong>
          {user ? (
            <button type="button" className="tourist-primary" onClick={() => navigate('/blogs')}>Read stories</button>
          ) : (
            <button type="button" className="tourist-primary" onClick={onRequireLogin}>Log in</button>
          )}
        </div>
      </TouristShell>
    )
  }

  const addFiles = (files: FileList | File[]) => {
    setError('')
    const list = Array.from(files)
    const room = MAX_MEDIA - media.length - uploads.filter((item) => !item.error).length
    if (list.length > room) setError(`A story can have at most ${MAX_MEDIA} photos and videos.`)
    list.slice(0, Math.max(room, 0)).forEach((file) => {
      const key = `${file.name}-${file.size}-${Math.random().toString(36).slice(2)}`
      const problem = precheck(file)
      setUploads((current) => [...current, { key, name: file.name, progress: 0, error: problem ?? undefined }])
      if (problem) return
      uploadMedia(file, (fraction) =>
        setUploads((current) => current.map((item) => (item.key === key ? { ...item, progress: fraction } : item))),
      )
        .then((uploaded) => {
          setMedia((current) => [...current, uploaded])
          setUploads((current) => current.filter((item) => item.key !== key))
        })
        .catch((uploadError) =>
          setUploads((current) =>
            current.map((item) =>
              item.key === key ? { ...item, error: getApiErrorMessage(uploadError, 'Upload failed.') } : item,
            ),
          ),
        )
    })
  }

  const removeMedia = (item: BlogMedia) => {
    setMedia((current) => current.filter((entry) => entry.id !== item.id))
    if (coverId === item.id) setCoverId(null)
    // Uploads not yet saved with a story are deleted right away; saved ones on the next save.
    if (!item.attached) void deleteMedia(item.id).catch(() => undefined)
  }

  const move = (index: number, step: -1 | 1) => {
    setMedia((current) => {
      const next = [...current]
      const target = index + step
      if (target < 0 || target >= next.length) return current
      ;[next[index], next[target]] = [next[target], next[index]]
      return next
    })
  }

  const onDrop = (event: DragEvent) => {
    event.preventDefault()
    setDragging(false)
    if (event.dataTransfer.files.length) addFiles(event.dataTransfer.files)
  }

  const titleError = title.trim().length < 5 ? 'Give your story a title (at least 5 characters).' : ''
  const bodyError = body.trim().length < MIN_BODY ? `Write at least ${MIN_BODY} characters.` : ''
  const uploading = uploads.some((item) => !item.error)

  const save = async (publish: boolean) => {
    setTouched(true)
    setError('')
    if (titleError || bodyError) return
    if (uploading) {
      setError('Wait for uploads to finish before saving.')
      return
    }
    setSaving(publish ? 'publish' : 'draft')
    const payload = {
      title: title.trim(),
      excerpt: excerpt.trim() || null,
      body: body.trim(),
      destination_slug: destination || null,
      place_slug: place || null,
      media_ids: media.map((item) => item.id),
      cover_media_id: coverId && media.some((item) => item.id === coverId) ? coverId : null,
      publish,
    }
    try {
      const saved = existing ? await updateMyPost(existing.id, payload) : await createMyPost(payload)
      if (publish && saved.status === 'pending') saveSentNotice(saved.title)
      navigate(publish && saved.status === 'published' ? `/blogs/${saved.slug}` : '/blogger')
      window.scrollTo({ top: 0 })
    } catch (saveError) {
      setError(getApiErrorMessage(saveError, 'Could not save your story.'))
      setSaving(null)
    }
  }

  const isPublished = existing?.status === 'published'
  const isWaiting = existing?.status === 'pending'
  const sentBack = existing?.status === 'rejected'
  const publishCopy = reviewed
    ? {
        title: isWaiting ? 'Waiting for review' : sentBack ? 'Changes needed' : isPublished ? 'Published' : 'Ready to share?',
        text: isWaiting
          ? 'An admin is reading this story. You can still change it; saving sends the newest version.'
          : isPublished
            ? 'Changes are reviewed again. Your story comes down while the admin reads the new version.'
            : 'An admin reads every story before it goes live. You’ll get an email when it’s published or if it needs changes.',
        primary: isWaiting ? 'Send updated version' : isPublished || sentBack ? 'Send changes for review' : 'Send for review',
        secondary: isWaiting ? 'Withdraw (save as draft)' : isPublished ? 'Unpublish (save as draft)' : 'Save draft',
      }
    : {
        title: isPublished ? 'Published' : 'Ready to share?',
        text: isPublished
          ? 'Changes go live as soon as you update. Unpublish to take the story down.'
          : 'Save a draft to keep working, or publish to share it with everyone.',
        primary: isPublished ? 'Update story' : 'Publish story',
        secondary: isPublished ? 'Unpublish (save as draft)' : 'Save draft',
      }
  const images = media.filter((item) => item.kind === 'image')
  const effectiveCover = coverId ?? images[0]?.id ?? null

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="blogger">
      <nav className="explore-breadcrumb" aria-label="Breadcrumb">
        <button type="button" onClick={() => navigate('/blogger')}>My stories</button>
        <span aria-hidden="true">/</span>
        <span>{existing || postId ? 'Edit story' : 'New story'}</span>
      </nav>

      {blocked && (
        <div className="explore-empty explore-empty--page">
          <strong>{blocked}</strong>
          <button type="button" className="tourist-primary" onClick={() => navigate('/blogger')}>Back to my stories</button>
        </div>
      )}

      {!blocked && !loaded && <div className="explore-skeleton-grid"><span /><span /></div>}

      {!blocked && loaded && (
        <div className="editor-layout">
          <div className="editor-main">
            <div className="editor-head">
              <h1>{existing ? 'Edit your story' : 'Write a story'}</h1>
              <div className="editor-mode" role="tablist" aria-label="Editor mode">
                <button type="button" role="tab" aria-selected={!preview} className={!preview ? 'is-active' : ''} onClick={() => setPreview(false)}>Write</button>
                <button type="button" role="tab" aria-selected={preview} className={preview ? 'is-active' : ''} onClick={() => setPreview(true)}>Preview</button>
              </div>
            </div>

            {preview ? (
              <div className="editor-preview">
                <h1>{title || 'Untitled story'}</h1>
                {excerpt && <p className="blog-lede">{excerpt}</p>}
                {body.trim() ? <BlogBody body={body} /> : <p className="editor-muted">Nothing written yet.</p>}
              </div>
            ) : (
              <div className="blogger-form editor-form">
                <label>
                  <span>Title</span>
                  <input
                    value={title}
                    maxLength={160}
                    placeholder="e.g. Three slow days in Bhaktapur"
                    aria-invalid={touched && Boolean(titleError)}
                    onChange={(event) => setTitle(event.target.value)}
                  />
                  {touched && titleError && <small className="editor-field-error">{titleError}</small>}
                </label>

                <div className="editor-row">
                  <label>
                    <span>Destination <small>(optional)</small></span>
                    <select
                      value={destination}
                      onChange={(event) => {
                        setDestination(event.target.value)
                        setPlace('')
                      }}
                    >
                      <option value="">Not about one place</option>
                      {destinations.map((item) => <option key={item.slug} value={item.slug}>{item.name}</option>)}
                    </select>
                  </label>
                  <label>
                    <span>Place <small>(optional)</small></span>
                    <select value={place} disabled={!destination || places.length === 0} onChange={(event) => setPlace(event.target.value)}>
                      <option value="">{destination ? 'Anywhere in the destination' : 'Choose a destination first'}</option>
                      {places.map((item) => <option key={item.slug} value={item.slug}>{item.name}</option>)}
                    </select>
                  </label>
                </div>

                <label>
                  <span>Your story</span>
                  <textarea
                    value={body}
                    rows={16}
                    maxLength={20000}
                    placeholder={'Tell other travelers what it was like.\n\n## Use a heading like this\n- And bullet points like this'}
                    aria-invalid={touched && Boolean(bodyError)}
                    onChange={(event) => setBody(event.target.value)}
                  />
                  <small className="editor-hint">
                    Leave a blank line between paragraphs. Start a line with <code>## </code> for a heading or <code>- </code> for a bullet point.
                    {' '}{body.trim().split(/\s+/).filter(Boolean).length} words.
                  </small>
                  {touched && bodyError && <small className="editor-field-error">{bodyError}</small>}
                </label>

                <label>
                  <span>Short summary <small>(optional, shown on story cards)</small></span>
                  <textarea value={excerpt} rows={2} maxLength={320} placeholder="We’ll use the start of your story if you leave this empty." onChange={(event) => setExcerpt(event.target.value)} />
                </label>
              </div>
            )}
          </div>

          <aside className="editor-side">
            <section className="editor-card">
              <h2>Photos and videos</h2>
              <p className="editor-muted">Up to {MAX_MEDIA}. Photos up to {MAX_IMAGE_MB} MB (JPEG, PNG, WebP). Videos up to {MAX_VIDEO_MB} MB (MP4, MOV, WebM). Only share media you took yourself.</p>
              <div
                className={`editor-drop${dragging ? ' editor-drop--active' : ''}`}
                onDragOver={(event) => {
                  event.preventDefault()
                  setDragging(true)
                }}
                onDragLeave={() => setDragging(false)}
                onDrop={onDrop}
              >
                <span aria-hidden="true">⤒</span>
                <p>Drag photos or videos here</p>
                <button type="button" className="tourist-secondary" onClick={() => fileInput.current?.click()}>Choose files</button>
                <input
                  ref={fileInput}
                  type="file"
                  multiple
                  hidden
                  accept={[...IMAGE_TYPES, ...VIDEO_TYPES].join(',')}
                  onChange={(event) => {
                    if (event.target.files) addFiles(event.target.files)
                    event.target.value = ''
                  }}
                />
              </div>

              {uploads.length > 0 && (
                <ul className="editor-uploads" aria-live="polite">
                  {uploads.map((item) => (
                    <li key={item.key} className={item.error ? 'is-error' : ''}>
                      <span className="editor-upload-name">{item.name}</span>
                      {item.error ? (
                        <>
                          <span className="editor-upload-error">{item.error}</span>
                          <button type="button" className="tourist-link-button" onClick={() => setUploads((current) => current.filter((entry) => entry.key !== item.key))}>Dismiss</button>
                        </>
                      ) : (
                        <span className="editor-progress"><span style={{ width: `${Math.round(item.progress * 100)}%` }} /></span>
                      )}
                    </li>
                  ))}
                </ul>
              )}

              {media.length > 0 && (
                <ul className="editor-media">
                  {media.map((item, index) => (
                    <li key={item.id} className={item.id === effectiveCover ? 'is-cover' : ''}>
                      <div className="editor-media-thumb">
                        {item.kind === 'image' ? <img src={item.url} alt="" /> : <video src={item.url} muted preload="metadata" />}
                        {item.kind === 'video' && <span className="editor-media-badge">▶ Video</span>}
                        {item.id === effectiveCover && <span className="editor-media-badge editor-media-badge--cover">Cover</span>}
                      </div>
                      <div className="editor-media-actions">
                        <span>{formatBytes(item.size_bytes)}</span>
                        {item.kind === 'image' && item.id !== effectiveCover && (
                          <button type="button" className="tourist-link-button" onClick={() => setCoverId(item.id)}>Make cover</button>
                        )}
                        <button type="button" aria-label="Move earlier" disabled={index === 0} onClick={() => move(index, -1)}>←</button>
                        <button type="button" aria-label="Move later" disabled={index === media.length - 1} onClick={() => move(index, 1)}>→</button>
                        <button type="button" className="tourist-link-button tourist-link-button--danger" onClick={() => removeMedia(item)}>Remove</button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="editor-card editor-publish">
              <h2>{publishCopy.title}</h2>
              {sentBack && existing?.review_note && (
                <div className="story-review-note" role="note">
                  <span>Note from the reviewer</span>
                  <p>{existing.review_note}</p>
                </div>
              )}
              <p className="editor-muted">{publishCopy.text}</p>
              {error && <p className="explore-error" role="alert">{error}</p>}
              <button type="button" className="tourist-primary tourist-primary--block" disabled={Boolean(saving)} onClick={() => void save(true)}>
                {saving === 'publish' ? 'Saving…' : publishCopy.primary}
              </button>
              <button type="button" className="tourist-secondary editor-secondary" disabled={Boolean(saving)} onClick={() => void save(false)}>
                {saving === 'draft' ? 'Saving…' : publishCopy.secondary}
              </button>
            </section>
          </aside>
        </div>
      )}
    </TouristShell>
  )
}
