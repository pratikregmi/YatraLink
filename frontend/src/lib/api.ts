import axios, { type AxiosRequestConfig, type InternalAxiosRequestConfig } from 'axios'

export type UserRole = 'TOURIST' | 'LOCAL_GUIDE' | 'PROVIDER' | 'ADMIN' | 'BLOGGER'

export type UserResponse = {
  id: number
  email: string
  full_name: string
  role: UserRole
  is_active: boolean
  email_verified_at?: string | null
}

export type EmailVerificationResult = {
  detail: string
  email: string
  role: UserRole
  full_name: string
}

export type ProviderCategory = 'guide' | 'sherpa' | 'trekking_guide' | 'porter' | 'driver'

export type ProviderResponse = {
  id: number
  user_id: number
  category: ProviderCategory
  bio: string
  years_experience: number
  daily_rate: string | null
  languages: string[]
  destinations: string[]
  status: 'pending' | 'approved' | 'rejected' | 'suspended'
}

const ACCESS_TOKEN_STORAGE_KEY = 'yatra-link-access-token'
const apiBaseUrl = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'

let inMemoryAccessToken: string | null = null

function getCsrfToken() {
  if (typeof document === 'undefined') {
    return null
  }

  const csrfCookie = document.cookie
    .split('; ')
    .find((cookie) => cookie.startsWith('csrf_token='))

  return csrfCookie ? decodeURIComponent(csrfCookie.slice('csrf_token='.length)) : null
}

export function hasCsrfToken() {
  return Boolean(getCsrfToken())
}

function getStoredAccessToken() {
  if (typeof window === 'undefined') {
    return inMemoryAccessToken
  }

  return window.sessionStorage.getItem(ACCESS_TOKEN_STORAGE_KEY) ?? inMemoryAccessToken
}

export function setStoredAccessToken(token: string | null) {
  inMemoryAccessToken = token

  if (typeof window !== 'undefined') {
    if (token) {
      window.sessionStorage.setItem(ACCESS_TOKEN_STORAGE_KEY, token)
      return
    }

    window.sessionStorage.removeItem(ACCESS_TOKEN_STORAGE_KEY)
  }
}

export function clearStoredAccessToken() {
  setStoredAccessToken(null)
}

export const apiClient = axios.create({
  baseURL: apiBaseUrl,
  timeout: 10000,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
})

const refreshClient = axios.create({
  baseURL: apiBaseUrl,
  timeout: 10000,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
})

let refreshPromise: Promise<string> | null = null

export function getApiErrorMessage(error: unknown, fallback: string) {
  if (!axios.isAxiosError(error)) {
    return error instanceof Error && error.message ? error.message : fallback
  }

  if (!error.response) {
    if (typeof navigator !== 'undefined' && navigator.onLine === false) {
      return 'You’re offline. This needs an internet connection, so try again when you’re back online.'
    }
    return error.code === 'ECONNABORTED'
      ? 'The YatraOne server took too long to respond. Make sure the backend is running, then try again.'
      : 'Can’t reach the YatraOne server. Make sure the backend is running, then try again.'
  }

  // 502/503/504 come from the proxy in front of the API (Vite in development, the
  // web server in production) when the backend is down or restarting.
  if ([502, 503, 504].includes(error.response.status)) {
    return 'Can’t reach the YatraOne server right now. Please try again in a moment.'
  }

  if (error.response.status >= 500) {
    return 'Something went wrong on our side. Please try again in a moment.'
  }

  const detail = error.response?.data?.detail

  if (Array.isArray(detail)) {
    const messages = detail
      .map((item: { msg?: string }) => item.msg)
      .filter(Boolean)
      .map((message) => message!.replace(/^Value error,\s*/i, ''))

    if (messages.length > 0) {
      return messages.join(' ')
    }
  }

  if (typeof detail === 'string' && detail) {
    return detail
  }

  return fallback
}

export function getApiErrorStatus(error: unknown): number | null {
  return axios.isAxiosError(error) ? error.response?.status ?? null : null
}

function isUnauthenticatedAuthEndpoint(url: string | undefined) {
  const path = url?.split(/[?#]/, 1)[0] ?? ''
  return /\/auth\/(?:refresh|logout|login|signup|verify-email(?:\/resend)?|password-reset\/(?:request|confirm)|(?:tourist|guide|blogger)\/(?:login|signup)|admin\/login)\/?$/.test(path)
}

function addCsrfHeader(config: InternalAxiosRequestConfig) {
  const csrfToken = getCsrfToken()
  if (!csrfToken) {
    return config
  }

  config.headers = axios.AxiosHeaders.from({
    ...(config.headers ?? {}),
    'X-CSRF-Token': csrfToken,
  })
  return config
}

apiClient.interceptors.request.use((config) => {
  const token = getStoredAccessToken()

  if (!token) {
    return addCsrfHeader(config)
  }

  config.headers = axios.AxiosHeaders.from({
    ...(config.headers ?? {}),
    Authorization: `Bearer ${token}`,
  })

  return addCsrfHeader(config)
})

refreshClient.interceptors.request.use(addCsrfHeader)

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config as (AxiosRequestConfig & { _retry?: boolean }) | undefined

    if (
      !error.response ||
      !originalRequest ||
      originalRequest._retry ||
      error.response.status !== 401 ||
      isUnauthenticatedAuthEndpoint(originalRequest.url)
    ) {
      return Promise.reject(error)
    }

    const hadAccessToken = Boolean(
      originalRequest.headers?.Authorization || getStoredAccessToken(),
    )

    try {
      const nextAccessToken = await refreshAccessToken()

      if (!nextAccessToken) {
        throw new Error('Refresh token response missing access token')
      }

      setStoredAccessToken(nextAccessToken)
      originalRequest._retry = true
      originalRequest.headers = axios.AxiosHeaders.from({
        ...(originalRequest.headers ?? {}),
        Authorization: `Bearer ${nextAccessToken}`,
      })

    } catch (refreshError) {
      clearStoredAccessToken()

      if (hadAccessToken && typeof window !== 'undefined') {
        window.location.assign('/login?reason=session_expired')
      }

      return Promise.reject(refreshError)
    }

    return apiClient(originalRequest)
  },
)

export async function refreshAccessToken() {
  if (!refreshPromise) {
    refreshPromise = refreshClient
      .post('/auth/refresh')
      .then((response) => {
        const accessToken = response.data?.access_token as string | undefined

        if (!accessToken) {
          throw new Error('No access token returned from refresh endpoint')
        }

        setStoredAccessToken(accessToken)
        return accessToken
      })
      .finally(() => {
        refreshPromise = null
      })
  }

  return refreshPromise
}

export async function verifyEmail(token: string) {
  const response = await apiClient.post('/auth/verify-email', { token })
  return response.data as EmailVerificationResult
}

export async function resendVerificationEmail(email: string) {
  const response = await apiClient.post('/auth/verify-email/resend', { email })
  return response.data as { detail: string }
}

export async function requestPasswordReset(email: string) {
  const response = await apiClient.post('/auth/password-reset/request', { email })
  return response.data as { detail: string }
}

export async function confirmPasswordReset(token: string, password: string, passwordConfirmation: string) {
  const response = await apiClient.post('/auth/password-reset/confirm', { token, password, password_confirmation: passwordConfirmation })
  return response.data as { detail: string }
}

export async function getHealthStatus() {
  const response = await apiClient.get('/health')
  return response.data
}

export async function onboardProvider(payload: {
  category: ProviderCategory
  bio: string
  years_experience: number
  daily_rate: string | null
  languages: string[]
  destinations: string[]
}) {
  const response = await apiClient.post('/providers/onboard', payload)
  return response.data as ProviderResponse
}

export async function getMyProvider() {
  const response = await apiClient.get('/providers/me')
  return response.data as ProviderResponse
}

export async function signupTourist(payload: {
  full_name: string
  email: string
  password: string
  password_confirmation: string
  role?: 'TOURIST' | 'LOCAL_GUIDE' | 'BLOGGER'
  consent_given: boolean
  service_category?: ProviderCategory
}) {
  const role = payload.role ?? 'TOURIST'
  const endpoint = SIGNUP_ENDPOINTS[role]
  const response = await apiClient.post(endpoint, {
    full_name: payload.full_name,
    email: payload.email,
    password: payload.password,
    password_confirmation: payload.password_confirmation,
    consent_given: payload.consent_given,
    service_category: payload.service_category,
  })
  return response.data as UserResponse
}

const SIGNUP_ENDPOINTS = {
  TOURIST: '/auth/tourist/signup',
  LOCAL_GUIDE: '/auth/guide/signup',
  BLOGGER: '/auth/blogger/signup',
} as const

const LOGIN_ENDPOINTS = {
  TOURIST: '/auth/tourist/login',
  LOCAL_GUIDE: '/auth/guide/login',
  ADMIN: '/auth/admin/login',
  BLOGGER: '/auth/blogger/login',
} as const

export async function loginTourist(payload: {
  email: string
  password: string
  role?: keyof typeof LOGIN_ENDPOINTS
}) {
  const endpoint = LOGIN_ENDPOINTS[payload.role ?? 'TOURIST']
  const response = await apiClient.post(
    endpoint,
    { email: payload.email, password: payload.password },
    { withCredentials: true },
  )
  setStoredAccessToken(response.data.access_token)
  return response.data as { access_token: string; token_type: string }
}

export async function logoutUser() {
  try {
    await apiClient.post('/auth/logout', {}, { withCredentials: true })
  } finally {
    clearStoredAccessToken()
  }
}

export async function getCurrentUser(token: string) {
  const response = await apiClient.get('/auth/me', {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  })
  return response.data as UserResponse
}

export async function signupUser(payload: {
  full_name: string
  email: string
  password: string
  password_confirmation?: string
  role?: 'TOURIST' | 'LOCAL_GUIDE' | 'BLOGGER'
  consent_given: boolean
  service_category?: ProviderCategory
}) {
  return signupTourist({
    full_name: payload.full_name,
    email: payload.email,
    password: payload.password,
    password_confirmation: payload.password_confirmation ?? payload.password,
    role: payload.role,
    consent_given: payload.consent_given,
    service_category: payload.service_category,
  })
}

export async function loginUser(payload: {
  email: string
  password: string
  role?: 'TOURIST' | 'LOCAL_GUIDE' | 'ADMIN' | 'BLOGGER'
}) {
  return loginTourist(payload)
}
