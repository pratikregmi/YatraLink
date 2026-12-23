import type { Dish } from '../explore/api'

export const CATEGORY_ICON: Record<string, string> = {
  newari: '🍛',
  street: '🥟',
  meal: '🍚',
  sweet: '🍮',
  drink: '🍵',
  mountain: '🏔️',
  tharu: '🌾',
}

export const DIET_LABEL: Record<Dish['diet'], string> = {
  veg: 'Vegetarian',
  meat: 'Meat',
  both: 'Veg or meat',
}
