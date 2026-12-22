import { useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { formatDay } from '../explore/labels'
import { listAdminReviews, setReviewHidden, type AdminReview } from './api'

export function AdminReviews({ onChanged }: { onChanged: () => void }) {
  const [reviews, setReviews] = useState<AdminReview[] | null>(null)
  const [error, setError] = useState('')

  const load = () => {
    listAdminReviews().then(setReviews).catch((loadError) => setError(getApiErrorMessage(loadError, 'Could not load reviews.')))
  }

  useEffect(load, [])

  const toggle = async (review: AdminReview) => {
    try {
      await setReviewHidden(review.id, !review.is_hidden)
      load()
      onChanged()
    } catch (toggleError) {
      setError(getApiErrorMessage(toggleError, 'Could not update this review.'))
    }
  }

  return (
    <div className="dashboard-panel">
      {error && <p className="explore-error" role="alert">{error}</p>}
      {reviews && reviews.length === 0 && (
        <div className="explore-empty">
          <strong>No reviews yet.</strong>
          <p>Travelers can review a guide after a completed booking.</p>
        </div>
      )}
      {reviews?.map((review) => (
        <article className="admin-card" key={review.id}>
          <div className="admin-card-top">
            <div>
              <h3>
                <span className="review-stars">{'★'.repeat(review.rating)}<span>{'★'.repeat(5 - review.rating)}</span></span>{' '}
                for {review.provider_name}
              </h3>
              <span className="admin-card-meta">by {review.tourist_name} · {formatDay(review.created_at)} · booking #{review.booking_id}</span>
            </div>
            {review.is_hidden && <span className="admin-pill admin-pill--bad">hidden</span>}
          </div>
          {review.comment ? <p>{review.comment}</p> : <p className="booking-note">No written comment.</p>}
          <div className="admin-actions">
            <button type="button" className={`tourist-link-button${review.is_hidden ? '' : ' tourist-link-button--danger'}`} onClick={() => void toggle(review)}>
              {review.is_hidden ? 'Show again' : 'Hide from public'}
            </button>
          </div>
        </article>
      ))}
    </div>
  )
}
