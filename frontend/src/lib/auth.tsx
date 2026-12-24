/* oxlint-disable react/only-export-components */

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'

import {
  clearStoredAccessToken,
  hasCsrfToken,
  logoutUser,
  refreshAccessToken,
  setStoredAccessToken,
  type UserResponse,
} from './api'
import {
  getMe,
  login as loginRequest,
  signup as signupRequest,
  type LoginPayload,
  type SignupPayload,
} from './api/auth'
import { clearOfflineData, isNetworkError, rememberedProfile, rememberProfile } from './offline'

export type SignupResult =
  | { status: 'verification_sent'; profile: UserResponse }
  | { status: 'signed_in'; profile: UserResponse }

type AuthContextValue = {
  user: UserResponse | null
  isAuthenticated: boolean
  loading: boolean
  login: (payload: LoginPayload) => Promise<UserResponse>
  signup: (payload: SignupPayload) => Promise<SignupResult>
  logout: () => Promise<void>
  refreshCurrentUser: () => Promise<UserResponse | null>
}

const AuthContext = createContext<AuthContextValue | undefined>(undefined)

export function getStoredToken() {
  if (typeof window === 'undefined') {
    return null
  }

  return window.sessionStorage.getItem('yatra-link-access-token')
}

export function setStoredToken(token: string) {
  setStoredAccessToken(token)
}

export function clearStoredToken() {
  clearStoredAccessToken()
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserResponse | null>(null)
  const [loading, setLoading] = useState(true)

  const fetchCurrentUser = useCallback(async (token: string) => {
    try {
      const profile = await getMe(token)
      rememberProfile(profile)
      setUser(profile)
      return profile
    } catch (error) {
      // No answer at all means offline or the server is unreachable, not a bad session:
      // keep the token and the last known profile so saved trip plans stay open.
      const known = isNetworkError(error) ? rememberedProfile<UserResponse>() : null
      if (known) {
        setUser(known)
        return known
      }
      clearStoredToken()
      setUser(null)
      return null
    }
  }, [])

  const refreshCurrentUser = useCallback(async () => {
    const token = getStoredToken()
    if (!token) {
      setUser(null)
      return null
    }

    return fetchCurrentUser(token)
  }, [fetchCurrentUser])

  useEffect(() => {
    const bootstrapSession = async () => {
      const token = getStoredToken()

      if (!token) {
        if (!hasCsrfToken()) {
          setUser(null)
          setLoading(false)
          return
        }

        try {
          const refreshedToken = await refreshAccessToken()
          await fetchCurrentUser(refreshedToken)
        } catch {
          setUser(null)
        } finally {
          setLoading(false)
        }
        return
      }

      try {
        await fetchCurrentUser(token)
      } catch {
        setUser(null)
      } finally {
        setLoading(false)
      }
    }

    void bootstrapSession()
  }, [fetchCurrentUser])

  const login = useCallback(async (payload: LoginPayload) => {
    const authResponse = await loginRequest(payload)
    setStoredToken(authResponse.access_token)
    const profile = await getMe(authResponse.access_token)
    setUser(profile)
    return profile
  }, [])

  const signup = useCallback(
    async (payload: SignupPayload): Promise<SignupResult> => {
      const created = await signupRequest(payload)
      // New accounts must confirm their email before they can log in. Only when the
      // server reports the address as already verified (verification switched off)
      // do we sign the user straight in.
      if (!created.email_verified_at) {
        return { status: 'verification_sent', profile: created }
      }
      const profile = await login({
        email: payload.email,
        password: payload.password,
        role: payload.role,
      })
      return { status: 'signed_in', profile }
    },
    [login],
  )

  const logout = useCallback(async () => {
    try {
      await logoutUser()
    } finally {
      clearStoredToken()
      clearOfflineData()
      setUser(null)
    }
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      isAuthenticated: Boolean(user),
      loading,
      login,
      signup,
      logout,
      refreshCurrentUser,
    }),
    [loading, login, logout, refreshCurrentUser, signup, user],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)

  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }

  return context
}
