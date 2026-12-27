import { TouristShell } from '../features/explore/TouristShell'

type NotFoundPageProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

/** Any address the app doesn't know, instead of quietly showing the home page. */
export function NotFoundPage({ navigate, onRequireLogin }: NotFoundPageProps) {
  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin}>
      <section className="explore-empty not-found" aria-labelledby="not-found-title">
        <strong id="not-found-title">We couldn’t find that page.</strong>
        <p>The link may be mistyped, or the page may have moved.</p>
        <div className="not-found-actions">
          <button type="button" className="tourist-primary" onClick={() => navigate('/explore')}>Explore Nepal</button>
          <button type="button" className="tourist-secondary" onClick={() => navigate('/')}>Go to the home page</button>
        </div>
      </section>
    </TouristShell>
  )
}
