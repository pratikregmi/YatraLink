import { useEffect, useState } from 'react'

import { getApiErrorMessage } from '../../lib/api'
import { useAuth } from '../../lib/auth'
import { listDestinations, type DestinationSummary } from '../explore/api'
import { TrustBadge } from '../explore/GuideCard'
import { destinationPhoto } from '../explore/photos'
import { TouristShell } from '../explore/TouristShell'
import { formatRupees, KIND_ICON, KIND_LABEL, listVehicles, type Vehicle, type VehicleKind } from './api'
import { ReserveDialog } from './ReserveDialog'
import { AddToTrip } from '../trips/AddToTrip'
import { MessageButton } from '../messages/MessageButton'
import '../stays/stays.css'
import './rentals.css'

type RentalsPageProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
}

const KINDS: VehicleKind[] = ['motorbike', 'scooter', 'car', 'jeep']

function readFilters() {
  const params = new URLSearchParams(window.location.search)
  const kind = params.get('kind') as VehicleKind | null
  return { destination: params.get('destination') ?? '', kind: kind && KINDS.includes(kind) ? kind : ('' as const) }
}

export function VehicleCard({ vehicle, onReserve }: { vehicle: Vehicle; onReserve: () => void }) {
  const facts = [
    `${vehicle.seats} seat${vehicle.seats === 1 ? '' : 's'}`,
    vehicle.transmission === 'automatic' ? 'Automatic' : vehicle.transmission === 'manual' ? 'Manual' : null,
    vehicle.with_driver ? 'With driver' : 'Self-drive',
  ].filter(Boolean)

  return (
    <article className="vehicle-card">
      <div className="vehicle-card-top">
        <span className="vehicle-card-icon" aria-hidden="true">{KIND_ICON[vehicle.kind]}</span>
        <div>
          <span className="vehicle-card-kind">{vehicle.kind_label}</span>
          <h3>{vehicle.title}</h3>
        </div>
      </div>
      <ul className="vehicle-card-facts">
        {facts.map((fact) => (
          <li key={fact}>{fact}</li>
        ))}
      </ul>
      {vehicle.description && <p className="vehicle-card-description">{vehicle.description}</p>}
      <span className="vehicle-card-where">📍 {vehicle.pickup_area}, {vehicle.destination.name}</span>
      <div className="vehicle-card-owner">
        <span>Listed by {vehicle.owner.name}</span>
        <TrustBadge level={vehicle.trust_level} />
      </div>
      <div className="vehicle-card-foot">
        <span className="vehicle-card-rate">
          <strong>{formatRupees(vehicle.daily_rate)}</strong> / day
        </span>
        <div className="vehicle-card-buttons">
          <AddToTrip kind="vehicle" refId={vehicle.id} name={vehicle.title} variant="small" />
          <MessageButton
            providerId={vehicle.owner.provider_id}
            name={vehicle.owner.name}
            about={vehicle.title}
            placeholder="Ask about pick-up, licence, helmets or anything else before you reserve."
            variant="small"
          />
          <button type="button" className="stay-card-book" onClick={onReserve}>
            Reserve
          </button>
        </div>
      </div>
    </article>
  )
}

export function RentalsPage({ navigate, onRequireLogin }: RentalsPageProps) {
  const { user } = useAuth()
  const [filters, setFilters] = useState(readFilters)
  const [destinations, setDestinations] = useState<DestinationSummary[]>([])
  const [vehicles, setVehicles] = useState<Vehicle[] | null>(null)
  const [loadedFor, setLoadedFor] = useState('')
  const [error, setError] = useState('')
  const [reserving, setReserving] = useState<Vehicle | null>(null)
  const [notice, setNotice] = useState('')

  const requestKey = `${filters.destination}|${filters.kind}`
  const loading = loadedFor !== requestKey

  useEffect(() => {
    listDestinations()
      .then(setDestinations)
      .catch(() => setDestinations([]))
  }, [])

  useEffect(() => {
    let active = true
    listVehicles(filters)
      .then((data) => {
        if (!active) return
        setVehicles(data)
        setError('')
      })
      .catch((loadError) => active && setError(getApiErrorMessage(loadError, 'Vehicles couldn’t load.')))
      .finally(() => active && setLoadedFor(`${filters.destination}|${filters.kind}`))
    return () => {
      active = false
    }
  }, [filters])

  useEffect(() => {
    const params = new URLSearchParams()
    if (filters.destination) params.set('destination', filters.destination)
    if (filters.kind) params.set('kind', filters.kind)
    const query = params.toString()
    window.history.replaceState({}, '', `/rentals${query ? `?${query}` : ''}`)
  }, [filters])

  const destination = destinations.find((item) => item.slug === filters.destination)
  const heroPhoto = destination ? destinationPhoto(destination.slug) : destinationPhoto('pokhara')
  const kindName = filters.kind ? KIND_LABEL[filters.kind].toLowerCase() : null

  const startReserve = (vehicle: Vehicle) => {
    setNotice('')
    if (!user) {
      onRequireLogin()
      return
    }
    if (user.role !== 'TOURIST') {
      setNotice('Reservations are made from a traveler account. Sign in as a traveler to reserve a vehicle.')
      return
    }
    setReserving(vehicle)
  }

  return (
    <TouristShell navigate={navigate} onRequireLogin={onRequireLogin} active="rentals">
      <section
        className="stays-hero rentals-hero"
        style={heroPhoto ? { backgroundImage: `linear-gradient(90deg, rgba(3, 18, 32, 0.86) 0%, rgba(3, 18, 32, 0.55) 48%, rgba(3, 18, 32, 0.1) 100%), linear-gradient(0deg, rgba(3, 18, 32, 0.55) 0%, rgba(3, 18, 32, 0) 45%), url(${heroPhoto.src})` } : undefined}
      >
        <div className="stays-hero-copy">
          <span className="stays-eyebrow">Bikes · scooters · cars · jeeps</span>
          <h1>{destination ? `Rent a ride in ${destination.name}` : 'Rent a ride in Nepal'}</h1>
          <p>Reserve directly from local owners at their own daily rate. You pay the owner at pick-up.</p>
        </div>
      </section>

      <div className="stays-finder">
        <div className="stays-finder-bar rentals-finder-bar">
        <label className="stays-finder-field stays-finder-field--where">
          <span>Where</span>
          <select
            value={filters.destination}
            onChange={(event) => setFilters((current) => ({ ...current, destination: event.target.value }))}
          >
            <option value="">All destinations</option>
            {destinations.map((item) => (
              <option key={item.slug} value={item.slug}>
                {item.name}
              </option>
            ))}
          </select>
        </label>
        <div className="rentals-kinds" role="group" aria-label="Vehicle type">
          <button
            type="button"
            className={filters.kind === '' ? 'is-active' : ''}
            aria-pressed={filters.kind === ''}
            onClick={() => setFilters((current) => ({ ...current, kind: '' }))}
          >
            All
          </button>
          {KINDS.map((kind) => (
            <button
              type="button"
              key={kind}
              className={filters.kind === kind ? 'is-active' : ''}
              aria-pressed={filters.kind === kind}
              onClick={() => setFilters((current) => ({ ...current, kind }))}
            >
              <span aria-hidden="true">{KIND_ICON[kind]}</span> {KIND_LABEL[kind]}
            </button>
          ))}
        </div>
        </div>
      </div>

      {notice && (
        <p className="rentals-notice" role="status">
          {notice}
        </p>
      )}
      {error && (
        <p className="explore-error" role="alert">
          {error}
        </p>
      )}

      <section className={loading ? 'rentals-results is-loading' : 'rentals-results'} aria-busy={loading}>
        {vehicles === null && !error && (
          <div className="vehicle-grid" aria-label="Loading">
            {[0, 1, 2].map((key) => (
              <div key={key} className="vehicle-card vehicle-card--skeleton" />
            ))}
          </div>
        )}

        {vehicles && vehicles.length > 0 && (
          <>
            <h2 className="destination-section-title">
              {vehicles.length} {kindName ?? 'vehicle'}
              {vehicles.length === 1 ? '' : 's'} to rent{destination ? ` in ${destination.name}` : ''}
            </h2>
            <div className="vehicle-grid">
              {vehicles.map((vehicle) => (
                <VehicleCard key={vehicle.id} vehicle={vehicle} onReserve={() => startReserve(vehicle)} />
              ))}
            </div>
          </>
        )}

        {vehicles && vehicles.length === 0 && (
          <div className="explore-empty rentals-empty">
            <span aria-hidden="true">{filters.kind ? KIND_ICON[filters.kind] : '🛵'}</span>
            <strong>
              No {kindName ? `${kindName}s` : 'vehicles'} listed{destination ? ` in ${destination.name}` : ''} yet.
            </strong>
            <p>
              Local owners add their own bikes and cars here. Until one does, you can still get a ride with Pathao from any
              destination page.
            </p>
            <div className="explore-chips">
              {(filters.destination || filters.kind) && (
                <button type="button" className="explore-chip" onClick={() => setFilters({ destination: '', kind: '' })}>
                  Show all vehicles
                </button>
              )}
              <button type="button" className="explore-chip" onClick={() => navigate(destination ? `/explore/${destination.slug}` : '/explore')}>
                {destination ? `Explore ${destination.name}` : 'Explore Nepal'}
              </button>
            </div>
          </div>
        )}
      </section>

      <aside className="rentals-owner-cta">
        <div>
          <strong>Own a bike, scooter, car or jeep?</strong>
          <span>Guide and driver accounts can list vehicles from their dashboard, at their own rate.</span>
        </div>
        <button
          type="button"
          className="tourist-link-button"
          onClick={() => navigate(user && (user.role === 'LOCAL_GUIDE' || user.role === 'PROVIDER') ? '/guide' : '/guide/signup')}
        >
          {user && (user.role === 'LOCAL_GUIDE' || user.role === 'PROVIDER') ? 'Open my dashboard →' : 'List a vehicle →'}
        </button>
      </aside>

      {reserving && (
        <ReserveDialog
          vehicle={reserving}
          onClose={() => setReserving(null)}
          onReserved={() => undefined}
        />
      )}
    </TouristShell>
  )
}
