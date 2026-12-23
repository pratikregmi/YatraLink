import { useEffect, useState } from 'react'

import { getFoodGuide, type Dish } from '../explore/api'
import { DishCard } from './DishCard'
import './food.css'

const FEATURED = ['momo', 'newari-khaja-set', 'juju-dhau', 'yomari', 'sekuwa', 'dal-bhat']

type TasteStripProps = {
  navigate: (path: string) => void
}

/** A taste of the food guide for the home page. Renders nothing until dishes load. */
export function TasteStrip({ navigate }: TasteStripProps) {
  const [dishes, setDishes] = useState<Dish[]>([])

  useEffect(() => {
    let active = true
    getFoodGuide()
      .then((data) => {
        if (!active) return
        const bySlug = new Map(data.dishes.map((dish) => [dish.slug, dish]))
        setDishes(FEATURED.flatMap((slug) => (bySlug.has(slug) ? [bySlug.get(slug)!] : [])))
      })
      .catch(() => undefined)
    return () => {
      active = false
    }
  }, [])

  if (dishes.length === 0) return null

  return (
    <section className="taste-strip" id="food">
      <div className="taste-strip-heading">
        <div>
          <span className="section-label">TASTE OF NEPAL</span>
          <h2>
            Newari feasts, momo and
            <br />
            <span>street food worth the trip.</span>
          </h2>
        </div>
        <button
          type="button"
          className="text-link"
          onClick={() => {
            navigate('/food')
            window.scrollTo({ top: 0 })
          }}
        >
          Explore Nepali food <span>→</span>
        </button>
      </div>
      <div className="taste-strip-grid">
        {dishes.map((dish) => (
          <DishCard key={dish.slug} dish={dish} navigate={navigate} compact />
        ))}
      </div>
    </section>
  )
}
