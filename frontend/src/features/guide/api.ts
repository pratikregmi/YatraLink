import { apiClient, type ProviderCategory } from '../../lib/api'
import type { Booking, BookingStatus, Guide } from '../explore/api'

export type VerificationType = 'id' | 'certificate' | 'experience' | 'phone'
export type VerificationStatus = 'pending' | 'approved' | 'rejected'

export type Verification = {
  id: number
  provider_id: number
  verification_type: VerificationType
  value: string
  status: VerificationStatus
  review_reason: string | null
  reviewed_at: string | null
}

export type AvailabilityDay = {
  id: number
  provider_id: number
  day: string
  is_blocked: boolean
  note: string | null
}

export type GuideProfileUpdate = Partial<{
  category: ProviderCategory
  bio: string
  years_experience: number
  daily_rate: string | null
  languages: string[]
  destinations: string[]
}>

export async function getMyGuideProfile() {
  const response = await apiClient.get('/providers/me')
  return response.data as Guide
}

export async function updateMyGuideProfile(changes: GuideProfileUpdate) {
  const response = await apiClient.patch('/providers/me', changes)
  return response.data as Guide
}

export async function listGuideBookings() {
  const response = await apiClient.get('/bookings')
  return response.data as Booking[]
}

export async function setBookingStatus(id: number, status: BookingStatus) {
  const response = await apiClient.patch(`/bookings/${id}/status`, { status })
  return response.data as Booking
}

export async function listMyVerifications() {
  const response = await apiClient.get('/providers/verifications')
  return response.data as Verification[]
}

export async function submitVerification(verification_type: VerificationType, value: string) {
  const response = await apiClient.post('/providers/verifications', { verification_type, value })
  return response.data as Verification
}

export async function listMyAvailability(start?: string, end?: string) {
  const response = await apiClient.get('/providers/availability', { params: start && end ? { start, end } : undefined })
  return response.data as AvailabilityDay[]
}

export async function setAvailability(day: string, is_blocked: boolean, note?: string) {
  const response = await apiClient.put('/providers/availability', { day, is_blocked, note: note?.trim() || null })
  return response.data as AvailabilityDay
}

/** Block or open every day from first to last (up to 60 days). */
export async function setAvailabilityRange(first_day: string, last_day: string, is_blocked: boolean, note?: string) {
  const response = await apiClient.put('/providers/availability/range', { first_day, last_day, is_blocked, note: note?.trim() || null })
  return response.data as AvailabilityDay[]
}
