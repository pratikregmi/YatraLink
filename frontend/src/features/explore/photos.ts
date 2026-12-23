import credits from './assets/photos/credits.json'

/**
 * Destination and place photos, stored in ./assets/photos.
 * All come from Wikimedia Commons under free licences (CC0 / CC BY / CC BY-SA);
 * credits.json records author, licence and source for each, and the UI shows them.
 * To add one: save <key>.jpg next to the others and add its entry to credits.json.
 */

export type PhotoCredit = {
  caption: string
  author: string
  license: string
  licenseUrl: string
  sourceUrl: string
}

export type Photo = PhotoCredit & { key: string; src: string }

const files = import.meta.glob('./assets/photos/*.jpg', { eager: true, query: '?url', import: 'default' }) as Record<
  string,
  string
>

const creditMap = credits as Record<string, PhotoCredit>

const PHOTOS: Record<string, Photo> = Object.fromEntries(
  Object.entries(files).flatMap(([path, src]) => {
    const key = path.split('/').pop()!.replace(/\.jpg$/, '')
    const credit = creditMap[key]
    return credit ? [[key, { key, src, ...credit }]] : []
  }),
)

// Places that share a photo with their destination.
const PLACE_ALIASES: Record<string, string> = {
  swayambhunath: 'kathmandu',
  'patan-durbar-square': 'patan',
  'bhaktapur-durbar-square': 'bhaktapur',
  'changu-narayan': 'nagarkot',
  'phewa-lake': 'pokhara',
  'maya-devi-temple': 'lumbini',
  'chitwan-national-park': 'chitwan',
  'bagh-bhairab-temple': 'kirtipur',
  'bandipur-bazaar': 'bandipur',
  'gangapurna-lake': 'manang',
  'manang-village': 'manang',
  'lo-manthang': 'mustang',
}

export function destinationPhoto(slug: string): Photo | undefined {
  return PHOTOS[slug]
}

export function placePhoto(slug: string): Photo | undefined {
  return PHOTOS[slug] ?? PHOTOS[PLACE_ALIASES[slug] ?? '']
}

export function allPhotos(): Photo[] {
  return Object.values(PHOTOS).sort((a, b) => a.caption.localeCompare(b.caption))
}

/** A bundled photo by its key (the file name without .jpg). */
export function photoByKey(key: string): Photo | undefined {
  return PHOTOS[key]
}
