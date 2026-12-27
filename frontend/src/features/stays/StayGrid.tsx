import { useEffect, useMemo, useRef, useState } from 'react'
import { flushSync } from 'react-dom'
import type { Stay } from './api'
import { StayCard, type StayCardActions } from './StayCard'

type StayGridProps = StayCardActions & {
  stays: Stay[]
  /** Short, unique name for this grid on the page (used for the card animation). */
  scope: string
  variant?: 'default' | 'two'
}

type ViewTransition = { ready: Promise<void>; finished: Promise<void> }
type ViewTransitionDocument = Document & { startViewTransition?: (update: () => void) => ViewTransition }

/** Runs a layout change as an animated view transition where the browser supports it. */
function animate(update: () => void): Promise<void> {
  const doc = document as ViewTransitionDocument
  const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  // A hidden tab can't animate; the browser would abort the transition anyway.
  if (!doc.startViewTransition || reduced || document.visibilityState === 'hidden') {
    flushSync(update)
    return Promise.resolve()
  }
  const transition = doc.startViewTransition(() => flushSync(update))
  // An aborted transition rejects both promises; the update itself has still run.
  transition.ready.catch(() => undefined)
  return transition.finished.catch(() => undefined)
}

/**
 * Cards in a grid. Opening a card widens it across its whole row, and the other cards of
 * that row move below it. Only one card is open at a time.
 */
export function StayGrid({ stays, scope, variant = 'default', ...actions }: StayGridProps) {
  const gridRef = useRef<HTMLDivElement>(null)
  const [columns, setColumns] = useState(1)
  const [openSlug, setOpenSlug] = useState<string | null>(null)

  useEffect(() => {
    const grid = gridRef.current
    if (!grid || typeof ResizeObserver === 'undefined') return
    // The observer also reports once right away, which sets the first column count.
    const observer = new ResizeObserver(() => {
      setColumns(Math.max(1, getComputedStyle(grid).gridTemplateColumns.split(' ').filter(Boolean).length))
    })
    observer.observe(grid)
    return () => observer.disconnect()
  }, [])

  const openIndex = openSlug ? stays.findIndex((stay) => stay.slug === openSlug) : -1
  const ordered = useMemo(() => {
    if (openIndex < 0) return stays
    const rowStart = Math.floor(openIndex / columns) * columns
    const rest = stays.filter((_, index) => index !== openIndex)
    return [...rest.slice(0, rowStart), stays[openIndex], ...rest.slice(rowStart)]
  }, [stays, openIndex, columns])

  const toggle = (slug: string) => {
    const next = slug === openSlug ? null : slug
    void animate(() => setOpenSlug(next)).then(() => {
      const card = document.getElementById(`${scope}-${next ?? slug}`)
      card?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
      if (next) card?.querySelector<HTMLElement>('.stay-card-close')?.focus({ preventScroll: true })
      else card?.querySelector<HTMLElement>('.stay-card-toggle')?.focus({ preventScroll: true })
    })
  }

  return (
    <div ref={gridRef} className={variant === 'two' ? 'stay-grid stay-grid--two' : 'stay-grid'}>
      {ordered.map((stay) => (
        <StayCard
          key={stay.slug}
          stay={stay}
          open={stay.slug === openSlug}
          onToggle={() => toggle(stay.slug)}
          transitionName={`${scope}-${stay.slug}`}
          {...actions}
        />
      ))}
    </div>
  )
}
