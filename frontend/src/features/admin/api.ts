import { apiClient, type ProviderCategory, type UserRole } from '../../lib/api'
import type { Verification, VerificationStatus } from '../guide/api'

export type ProviderStatus = 'pending' | 'approved' | 'rejected' | 'suspended'

export type AdminOverview = {
  users_by_role: Record<string, number>
  unverified_emails: number
  providers_by_status: Record<string, number>
  pending_verifications: number
  bookings_by_status: Record<string, number>
  reviews_total: number
  reviews_hidden: number
}

export type AdminProvider = {
  id: number
  user_id: number
  full_name: string
  email: string
  email_verified: boolean
  category: ProviderCategory
  bio: string
  years_experience: number
  daily_rate: string | null
  languages: string[]
  destinations: string[]
  status: ProviderStatus
  profile_complete: boolean
  trust_level: string
  created_at: string | null
  verifications: Verification[]
}

export type AdminUser = {
  id: number
  full_name: string
  email: string
  role: UserRole
  is_active: boolean
  consent_at: string | null
  email_verified_at: string | null
}

export type AdminReview = {
  id: number
  booking_id: number
  provider_id: number
  provider_name: string
  tourist_name: string
  rating: number
  comment: string | null
  is_hidden: boolean
  created_at: string
}

export async function getOverview() {
  return (await apiClient.get('/admin/overview')).data as AdminOverview
}

export async function listAdminProviders(status?: ProviderStatus) {
  return (await apiClient.get('/admin/providers', { params: status ? { status } : undefined })).data as AdminProvider[]
}

export async function reviewProvider(id: number, status: ProviderStatus) {
  return (await apiClient.patch(`/admin/providers/${id}/review`, { status })).data as { status: ProviderStatus }
}

export async function reviewVerification(providerId: number, verificationId: number, status: VerificationStatus, reason?: string) {
  return (
    await apiClient.patch(`/admin/providers/${providerId}/verifications/${verificationId}/review`, {
      status,
      reason: reason?.trim() || null,
    })
  ).data as Verification
}

export async function listAdminUsers() {
  return (await apiClient.get('/admin/users')).data as AdminUser[]
}

export async function setUserActive(id: number, is_active: boolean) {
  return (await apiClient.patch(`/admin/users/${id}/status`, { is_active })).data as AdminUser
}

export async function listAdminReviews() {
  return (await apiClient.get('/admin/reviews')).data as AdminReview[]
}

export async function setReviewHidden(id: number, hidden: boolean) {
  return (await apiClient.patch(`/admin/reviews/${id}/${hidden ? 'hide' : 'show'}`)).data
}
