import { useEffect, type ReactNode } from 'react'

import { useAuth } from '../../lib/auth'

type ProtectedRouteProps = {
  children: ReactNode
  navigate: (path: string) => void
}

export function ProtectedRoute({ children, navigate }: ProtectedRouteProps) {
  const { user, loading } = useAuth()
  const signedOut = !loading && !user

  // Redirect after rendering: navigating while rendering updates App mid-render.
  useEffect(() => {
    if (signedOut) navigate('/login')
  }, [signedOut, navigate])

  if (loading || !user) {
    return null
  }

  return children
}
