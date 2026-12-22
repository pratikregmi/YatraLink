import type { Photo } from './photos'

/** Attribution line required by the CC licences: author, licence, source, and that it was resized. */
export function PhotoCreditLine({ photo, className = '' }: { photo: Photo; className?: string }) {
  return (
    <span className={`photo-credit ${className}`.trim()}>
      {photo.caption} · Photo:{' '}
      <a href={photo.sourceUrl} target="_blank" rel="noreferrer noopener">
        {photo.author}
      </a>
      ,{' '}
      {photo.licenseUrl ? (
        <a href={photo.licenseUrl} target="_blank" rel="noreferrer noopener">
          {photo.license}
        </a>
      ) : (
        photo.license
      )}
      , resized
    </span>
  )
}
