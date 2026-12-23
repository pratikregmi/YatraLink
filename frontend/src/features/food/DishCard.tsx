import type { Dish } from '../explore/api'
import { PhotoCreditLine } from '../explore/PhotoCredit'
import { photoByKey } from '../explore/photos'
import { CATEGORY_ICON, DIET_LABEL } from './dishMeta'
import './food.css'

type DishCardProps = {
  dish: Dish
  navigate: (path: string) => void
  /** Smaller card without the destination list, for destination pages and the home strip. */
  compact?: boolean
  highlight?: boolean
}

export function DishCard({ dish, navigate, compact = false, highlight = false }: DishCardProps) {
  const photo = dish.photo ? photoByKey(dish.photo) : undefined
  const go = (path: string) => {
    navigate(path)
    window.scrollTo({ top: 0 })
  }

  return (
    <article id={compact ? undefined : `dish-${dish.slug}`} className={`dish-card${compact ? ' dish-card--compact' : ''}${highlight ? ' dish-card--focus' : ''}`}>
      <div className={`dish-card-media dish-tone-${dish.category}`}>
        {photo ? (
          <img src={photo.src} alt={photo.caption} loading="lazy" decoding="async" />
        ) : (
          <span className="dish-card-icon" aria-hidden="true">{CATEGORY_ICON[dish.category] ?? '🍽️'}</span>
        )}
        <span className="dish-card-category">{dish.category_label}</span>
      </div>
      <div className="dish-card-body">
        <h3>
          {compact ? (
            <button type="button" onClick={() => go(`/food#dish-${dish.slug}`)}>{dish.name}</button>
          ) : (
            dish.name
          )}
          {dish.local_name && <small>{dish.local_name}</small>}
        </h3>
        <p className="dish-card-description">{dish.description}</p>
        {!compact && dish.occasion && <p className="dish-card-occasion"><span aria-hidden="true">🎉</span> {dish.occasion}</p>}
        <p className="dish-card-where">
          <strong>Where to try:</strong> {dish.where_note}
        </p>
        <div className="dish-card-footer">
          <span className={`dish-diet dish-diet--${dish.diet}`}>{DIET_LABEL[dish.diet]}</span>
          {!compact && (
            <div className="dish-card-places" aria-label="Destinations">
              {dish.destinations.slice(0, 6).map((destination) => (
                <button key={destination.slug} type="button" onClick={() => go(`/explore/${destination.slug}`)}>
                  {destination.name}
                </button>
              ))}
              {dish.destinations.length > 6 && <span>+{dish.destinations.length - 6} more</span>}
            </div>
          )}
        </div>
        {!compact && photo && <PhotoCreditLine photo={photo} className="dish-card-credit" />}
      </div>
    </article>
  )
}
