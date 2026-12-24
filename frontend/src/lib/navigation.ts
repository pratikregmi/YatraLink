// Where to send a traveler after they log in from a gated page (guides, trips).
export const RETURN_TO_KEY = 'yatra-return-to'

/** Client-side navigation for components that are not handed App's navigate. */
export function goTo(path: string) {
  window.history.pushState({}, '', path)
  window.dispatchEvent(new PopStateEvent('popstate'))
  window.scrollTo({ top: 0 })
}

/** Remember this page, then open the traveler log-in. */
export function requireTravelerLoginHere() {
  window.sessionStorage.setItem(RETURN_TO_KEY, `${window.location.pathname}${window.location.search}${window.location.hash}`)
  goTo('/tourist/login')
}
