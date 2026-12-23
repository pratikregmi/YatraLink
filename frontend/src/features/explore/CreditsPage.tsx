import { PhotoCreditLine } from './PhotoCredit'
import { allPhotos } from './photos'
import { TouristShell } from './TouristShell'

type CreditsPageProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

export function CreditsPage({ navigate, onRequireLogin }: CreditsPageProps) {
  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin}>
      <section className="credits-page">
        <span className="explore-eyebrow">Thank you</span>
        <h1>Photo credits</h1>
        <p className="booking-note">
          Photos come from Wikimedia Commons under free licences. They were resized for the web. Follow each link for the
          original and its full licence. The short Bhaktapur video is made from the Bhaktapur Durbar Square, Pottery
          Square and Nyatapola Temple photos below.
        </p>
        <ul className="credits-grid">
          {allPhotos().map((photo) => (
            <li key={photo.key}>
              <img src={photo.src} alt={photo.caption} loading="lazy" decoding="async" />
              <PhotoCreditLine photo={photo} />
            </li>
          ))}
        </ul>
      </section>
    </TouristShell>
  )
}
