import { useCallback, useState } from 'react'

import type { LatLng } from './geo'

export type UserLocationState =
  | { status: 'idle' }
  | { status: 'locating' }
  | { status: 'ready'; position: LatLng; accuracyMeters: number }
  | { status: 'denied' }
  | { status: 'unavailable'; message: string }

/**
 * Asks the browser for the traveler's position only when they press the button.
 * The position stays in this page's memory: it is never stored or sent to our server.
 */
export function useUserLocation() {
  const [state, setState] = useState<UserLocationState>({ status: 'idle' })

  const request = useCallback(() => {
    if (!('geolocation' in navigator)) {
      setState({ status: 'unavailable', message: 'This browser can’t share your location.' })
      return
    }
    setState({ status: 'locating' })
    navigator.geolocation.getCurrentPosition(
      (result) =>
        setState({
          status: 'ready',
          position: { lat: result.coords.latitude, lng: result.coords.longitude },
          accuracyMeters: result.coords.accuracy,
        }),
      (failure) =>
        setState(
          failure.code === failure.PERMISSION_DENIED
            ? { status: 'denied' }
            : { status: 'unavailable', message: 'We couldn’t find your location. Try again in a moment.' },
        ),
      { enableHighAccuracy: false, timeout: 15000, maximumAge: 5 * 60 * 1000 },
    )
  }, [])

  return { state, request }
}
