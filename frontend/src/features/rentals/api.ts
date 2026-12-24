import { apiClient } from '../../lib/api'
import type { Guide } from '../explore/api'

export type VehicleKind = 'motorbike' | 'scooter' | 'car' | 'jeep'
export type Transmission = 'manual' | 'automatic'
export type RentalStatus = 'requested' | 'accepted' | 'declined' | 'cancelled' | 'completed'

type PlaceRef = { slug: string; name: string }

export type Vehicle = {
  id: number
  kind: VehicleKind
  kind_label: string
  title: string
  description: string | null
  seats: number
  transmission: Transmission | null
  with_driver: boolean
  daily_rate: string
  currency: 'NPR'
  destination: PlaceRef
  pickup_area: string
  owner: { provider_id: number; name: string }
  trust_level: Guide['trust_level']
}

export type MyVehicle = Omit<Vehicle, 'owner' | 'trust_level'> & { is_active: boolean; hidden_by_admin: boolean }

export type VehicleInput = {
  kind: VehicleKind
  title: string
  description: string | null
  seats: number
  transmission: Transmission | null
  with_driver: boolean
  daily_rate: string
  destination_slug: string
  pickup_area: string
  is_active: boolean
}

export type Reservation = {
  id: number
  status: RentalStatus
  first_day: string
  last_day: string
  days: number
  price_snapshot: string
  currency: 'NPR'
  notes: string | null
  vehicle: {
    id: number
    title: string
    kind: VehicleKind
    kind_label: string
    with_driver: boolean
    destination: PlaceRef
    pickup_area: string
  }
  owner: { provider_id: number; name: string }
  tourist_name: string
  created_at: string | null
}

export const KIND_ICON: Record<VehicleKind, string> = { motorbike: '🏍️', scooter: '🛵', car: '🚗', jeep: '🚙' }
export const KIND_LABEL: Record<VehicleKind, string> = { motorbike: 'Motorbike', scooter: 'Scooter', car: 'Car', jeep: 'Jeep' }
export const RENTAL_STATUS_LABELS: Record<RentalStatus, string> = {
  requested: 'Waiting for the owner',
  accepted: 'Confirmed',
  declined: 'Declined',
  cancelled: 'Cancelled',
  completed: 'Returned',
}

export function formatRupees(value: string | number) {
  const amount = Number(value)
  if (!Number.isFinite(amount)) return ''
  return `Rs ${amount.toLocaleString('en-IN', { maximumFractionDigits: amount % 1 === 0 ? 0 : 2 })}`
}

export async function listVehicles(params: { destination?: string; kind?: VehicleKind | '' }) {
  const response = await apiClient.get('/rentals/vehicles', {
    params: { destination: params.destination || undefined, kind: params.kind || undefined },
  })
  return response.data as Vehicle[]
}

export async function listMyVehicles() {
  const response = await apiClient.get('/rentals/my-vehicles')
  return response.data as MyVehicle[]
}

export async function addVehicle(input: VehicleInput) {
  const response = await apiClient.post('/rentals/my-vehicles', input)
  return response.data as MyVehicle
}

export async function updateVehicle(id: number, input: VehicleInput) {
  const response = await apiClient.put(`/rentals/my-vehicles/${id}`, input)
  return response.data as MyVehicle
}

export async function reserveVehicle(input: { vehicle_id: number; first_day: string; last_day: string; notes: string }) {
  const response = await apiClient.post('/rentals/reservations', { ...input, notes: input.notes.trim() || null })
  return response.data as Reservation
}

export async function listReservations() {
  const response = await apiClient.get('/rentals/reservations')
  return response.data as Reservation[]
}

export async function setReservationStatus(id: number, status: RentalStatus) {
  const response = await apiClient.patch(`/rentals/reservations/${id}/status`, { status })
  return response.data as Reservation
}
