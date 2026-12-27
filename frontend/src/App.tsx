import { useEffect, useLayoutEffect, useRef, useState, type FormEvent } from 'react'

import { AuthModal } from './components/auth/AuthModal'
import { Logo } from './components/brand/Logo'
import { SiteHeader } from './components/layout/SiteHeader'
import { ProtectedRoute } from './components/auth/ProtectedRoute'
import { RETURN_TO_KEY } from './lib/navigation'
import { AdminPage } from './features/admin/AdminPage'
import { BlogAuthorPage } from './features/blogs/BlogAuthorPage'
import { BlogEditor } from './features/blogs/BlogEditor'
import { BloggerDashboard } from './features/blogs/BloggerDashboard'
import { BlogPostPage } from './features/blogs/BlogPostPage'
import { BlogsPage } from './features/blogs/BlogsPage'
import { StoriesStrip } from './features/blogs/StoriesStrip'
import { CommunityPage } from './features/cultures/CommunityPage'
import { CulturesPage } from './features/cultures/CulturesPage'
import { FoodPage } from './features/food/FoodPage'
import { TasteStrip } from './features/food/TasteStrip'
import { StaysPage } from './features/stays/StaysPage'
import { RentalsPage } from './features/rentals/RentalsPage'
import { ExperiencesPage } from './features/experiences/ExperiencesPage'
import { ExperiencePage } from './features/experiences/ExperiencePage'
import { StaysStrip } from './features/stays/StaysStrip'
import { CreditsPage } from './features/explore/CreditsPage'
import { DestinationPage } from './features/explore/DestinationPage'
import { ExplorePage } from './features/explore/ExplorePage'
import { GuideProfilePage } from './features/explore/GuideProfilePage'
import { PopularDestinations } from './features/explore/PopularDestinations'
import { TripsPage } from './features/explore/TripsPage'
import { PlanPage } from './features/trips/PlanPage'
import { SharedPlanPage } from './features/trips/SharedPlanPage'
import { MessagesPage } from './features/messages/MessagesPage'
import { PermitsPage } from './features/travel/PermitsPage'
import { SafetyPage } from './features/travel/SafetyPage'
import { GuideDashboard } from './features/guide/GuideDashboard'
import type { UserResponse } from './lib/api'
import { useAuth } from './lib/auth'
import { AccountPage } from './routes/AccountPage'
import ProviderOnboarding from './routes/provider/Onboarding'
import { NotFoundPage } from './routes/NotFoundPage'
import { ResetPasswordPage } from './routes/ResetPasswordPage'
import { VerifyEmailPage } from './routes/VerifyEmailPage'
import './App.css'

const services = [
  {
    icon: '◉',
    title: 'Local Guides',
    description:
      'Meet local people who know Nepal and can make your journey easier.',
  },
  {
    icon: '⌁',
    title: 'Trekking',
    description:
      'Find guides, Sherpas, porters and trekking professionals for your adventure.',
  },
  {
    icon: '↗',
    title: 'Transport',
    description:
      'Connect with local drivers and transportation services.',
  },
  {
    icon: '✦',
    title: 'Experiences',
    description:
      'Discover authentic experiences and places beyond the usual tourist routes.',
  },
]

// Homepage scroll-reveal targets. Scoped to <main> and <footer> so the auth
// modal (rendered inside .landing-page) is never touched. Stagger timing for
// these lives in App.css.
const REVEAL_SELECTOR = [
  '.intro-left',
  '.intro-right',
  '.section-heading',
  '.service-card',
  '.how-content > .section-label',
  '.how-content > h2',
  '.how-content > .how-description',
  '.step',
  '.visual-card',
  '.trust-inner > *',
  '.final-content > *',
  '.footer-cta',
  '.footer-main > *',
].join(', ')

const NON_LANDING_PATHS = ['/account', '/provider/onboarding', '/verify-email', '/reset-password', '/explore', '/trips', '/guide', '/admin', '/credits', '/blogs', '/blogger', '/food', '/stays', '/cultures', '/permits', '/messages', '/safety', '/experiences']
const NON_LANDING_PREFIXES = ['/explore/', '/guides/', '/blogs/', '/blogger/', '/cultures/', '/trips/', '/messages/', '/experiences/']

function isLandingPath(pathname: string) {
  return !NON_LANDING_PATHS.includes(pathname) && !NON_LANDING_PREFIXES.some((prefix) => pathname.startsWith(prefix))
}

function takeReturnPath() {
  const value = window.sessionStorage.getItem(RETURN_TO_KEY)
  window.sessionStorage.removeItem(RETURN_TO_KEY)
  return value && value.startsWith('/') && !value.startsWith('//') ? value : null
}

function landingPathFor(profile: UserResponse) {
  if (profile.role === 'TOURIST') {
    return takeReturnPath() ?? '/'
  }
  window.sessionStorage.removeItem(RETURN_TO_KEY)
  if (profile.role === 'ADMIN') return '/admin'
  if (profile.role === 'BLOGGER') return '/blogger'
  return '/guide'
}

function homeFor(user: UserResponse | null) {
  if (!user) return null
  if (user.role === 'ADMIN') return { path: '/admin', label: 'Admin' }
  if (user.role === 'TOURIST') return { path: '/account', label: 'My Account' }
  if (user.role === 'BLOGGER') return { path: '/blogger', label: 'My stories' }
  return { path: '/guide', label: 'Dashboard' }
}

// Paths that open the sign-up / log-in modal on top of the landing page.
const AUTH_PATH_PATTERN = /^\/(?:(?:tourist|guide|storyteller)\/(?:signup|login)|login|signup)$/

function isAuthPath(pathname: string) {
  return AUTH_PATH_PATTERN.test(pathname)
}

function App() {
  const { user, loading, logout, refreshCurrentUser } = useAuth()
  const [authOpen, setAuthOpen] = useState(() => isAuthPath(window.location.pathname))
  const authTriggerRef = useRef<HTMLButtonElement | null>(null)
  const landingRef = useRef<HTMLDivElement | null>(null)
  const [path, setPath] = useState(window.location.pathname)
  const [heroQuery, setHeroQuery] = useState('')
  const roleAuthRoute = path.match(/^\/(tourist|guide|storyteller)\/(signup|login)$/)
  const authMode = roleAuthRoute?.[2] ?? (path === '/login' ? 'login' : path === '/signup' ? 'signup' : undefined)
  const prefilledEmail = new URLSearchParams(window.location.search).get('email') ?? undefined

  useEffect(() => {
    const handlePopState = () => {
      setPath(window.location.pathname)
      setAuthOpen(isAuthPath(window.location.pathname))
    }
    window.addEventListener('popstate', handlePopState)
    return () => window.removeEventListener('popstate', handlePopState)
  }, [])

  const isLandingRoute = isLandingPath(path)
  const isTourist = user?.role === 'TOURIST'

  // Reveal homepage sections as they scroll into view. Progressive enhancement:
  // nothing is hidden unless this effect runs, and it bails out entirely for
  // reduced-motion users or browsers without IntersectionObserver. Must stay
  // above the early returns below to keep hook order stable.
  useLayoutEffect(() => {
    const root = landingRef.current
    if (!isLandingRoute || !root || !('IntersectionObserver' in window)) {
      return
    }
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      return
    }

    const targets = Array.from(root.querySelectorAll('main, footer')).flatMap((section) =>
      Array.from(section.querySelectorAll<HTMLElement>(REVEAL_SELECTOR)),
    )

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible')
            observer.unobserve(entry.target)
          }
        })
      },
      { threshold: 0.12, rootMargin: '0px 0px -6% 0px' },
    )

    targets.forEach((target) => {
      target.setAttribute('data-reveal', '')
      observer.observe(target)
    })
    root.setAttribute('data-motion', 'ready')

    return () => {
      observer.disconnect()
      root.removeAttribute('data-motion')
      targets.forEach((target) => {
        target.removeAttribute('data-reveal')
        target.classList.remove('is-visible')
      })
    }
  }, [isLandingRoute])

  const navigate = (nextPath: string) => {
    window.history.pushState({}, '', nextPath)
    const pathname = window.location.pathname
    setPath(pathname)
    if (isAuthPath(pathname)) {
      setAuthOpen(true)
    }
  }

  // Remember the page a traveler was on, then open the traveler log-in.
  const requireTravelerLogin = () => {
    window.sessionStorage.setItem(RETURN_TO_KEY, `${window.location.pathname}${window.location.search}${window.location.hash}`)
    navigate('/tourist/login')
  }

  const submitHeroSearch = (event: FormEvent) => {
    event.preventDefault()
    const query = heroQuery.trim()
    navigate(query ? `/explore?q=${encodeURIComponent(query)}` : '/explore')
    window.scrollTo({ top: 0 })
  }

  const exploreRoute = path.match(/^\/explore\/([a-z0-9-]+)\/?$/)
  const guideRoute = path.match(/^\/guides\/(\d+)\/?$/)
  const experienceRoute = path.match(/^\/experiences\/(\d+)\/?$/)
  const blogAuthorRoute = path.match(/^\/blogs\/authors\/(\d+)\/?$/)
  const blogPostRoute = blogAuthorRoute ? null : path.match(/^\/blogs\/([a-z0-9-]+)\/?$/)
  const cultureRoute = path.match(/^\/cultures\/([a-z0-9-]+)\/?$/)
  const planRoute = path.match(/^\/trips\/plans\/(\d+)\/?$/)
  const sharedPlanRoute = path.match(/^\/trips\/shared\/([A-Za-z0-9_-]{20,64})\/?$/)
  const messagesRoute = path.match(/^\/messages(?:\/(\d+))?\/?$/)
  const blogEditRoute = path.match(/^\/blogger\/posts\/(\d+)\/?$/)

  if (path === '/account') {
    if (loading) {
      return (
        <div className="auth-route-shell">
          <div className="auth-route-card">
            <span className="eyebrow">YatraOne</span>
            <h1>Loading your profile...</h1>
          </div>
        </div>
      )
    }

    return (
      <ProtectedRoute navigate={navigate}>
        <AccountPage navigate={navigate} />
      </ProtectedRoute>
    )
  }

  if (path === '/provider/onboarding') {
    if (loading) {
      return (
        <div className="auth-route-shell">
          <div className="auth-route-card">
            <span className="eyebrow">YatraOne</span>
            <h1>Loading your profile...</h1>
          </div>
        </div>
      )
    }

    if (user?.role === 'TOURIST') {
      return (
        <div className="auth-route-shell">
          <div className="auth-route-card">
            <span className="eyebrow">Traveler account</span>
            <h1>Guide profiles need a guide account</h1>
            <p>
              You’re signed in as a traveler. To offer services on YatraOne, sign up separately as a local guide
              with a different email address.
            </p>
            <button type="button" className="primary-button" onClick={() => navigate('/explore')}>
              Back to exploring
            </button>
          </div>
        </div>
      )
    }

    return (
      <ProtectedRoute navigate={navigate}>
        <ProviderOnboarding
          navigate={navigate}
          onComplete={async () => {
            await refreshCurrentUser()
          }}
        />
      </ProtectedRoute>
    )
  }

  if (path === '/verify-email') {
    return <VerifyEmailPage navigate={navigate} />
  }

  if (path === '/reset-password') {
    return <ResetPasswordPage navigate={navigate} />
  }

  if (path === '/explore') {
    return <ExplorePage navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (exploreRoute) {
    return (
      <DestinationPage key={exploreRoute[1]} slug={exploreRoute[1]} navigate={navigate} onRequireLogin={requireTravelerLogin} />
    )
  }

  if (guideRoute) {
    return (
      <GuideProfilePage
        key={guideRoute[1]}
        guideId={Number(guideRoute[1])}
        navigate={navigate}
        onRequireLogin={requireTravelerLogin}
      />
    )
  }

  if (path === '/credits') {
    return <CreditsPage navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (path === '/admin') {
    return <AdminPage navigate={navigate} />
  }

  if (path === '/guide') {
    return loading ? null : <GuideDashboard navigate={navigate} onRequireLogin={() => navigate('/guide/login')} />
  }

  if (path === '/stays') {
    return <StaysPage navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (path === '/experiences') {
    return <ExperiencesPage navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (experienceRoute) {
    return <ExperiencePage key={experienceRoute[1]} id={Number(experienceRoute[1])} navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (path === '/rentals') {
    return <RentalsPage navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (path === '/cultures') {
    return <CulturesPage navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (cultureRoute) {
    return <CommunityPage key={cultureRoute[1]} slug={cultureRoute[1]} navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (path === '/safety') {
    return <SafetyPage navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (path === '/permits') {
    return <PermitsPage navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (path === '/food') {
    return <FoodPage navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (path === '/blogs') {
    return <BlogsPage navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (blogAuthorRoute) {
    return (
      <BlogAuthorPage key={blogAuthorRoute[1]} userId={Number(blogAuthorRoute[1])} navigate={navigate} onRequireLogin={requireTravelerLogin} />
    )
  }

  if (blogPostRoute) {
    return <BlogPostPage key={blogPostRoute[1]} slug={blogPostRoute[1]} navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (path === '/blogger') {
    return loading ? null : <BloggerDashboard navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (path === '/blogger/new' || blogEditRoute) {
    return loading ? null : (
      <BlogEditor
        key={blogEditRoute?.[1] ?? 'new'}
        postId={blogEditRoute ? Number(blogEditRoute[1]) : null}
        navigate={navigate}
        onRequireLogin={requireTravelerLogin}
      />
    )
  }

  if (messagesRoute) {
    return loading ? null : (
      <MessagesPage conversationId={messagesRoute[1] ? Number(messagesRoute[1]) : null} navigate={navigate} onRequireLogin={requireTravelerLogin} />
    )
  }

  if (sharedPlanRoute) {
    return loading ? null : <SharedPlanPage key={sharedPlanRoute[1]} token={sharedPlanRoute[1]} navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (planRoute) {
    return loading ? null : <PlanPage key={planRoute[1]} planId={Number(planRoute[1])} navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (path === '/trips') {
    return loading ? null : <TripsPage navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  if (path !== '/' && !isAuthPath(path)) {
    return <NotFoundPage navigate={navigate} onRequireLogin={requireTravelerLogin} />
  }

  return (
    <div className="landing-page" ref={landingRef}>
      <SiteHeader
        navigate={navigate}
        active="home"
        placement="overlay"
        onGetStarted={(trigger) => {
          authTriggerRef.current = trigger
          setAuthOpen(true)
        }}
      />

      <main>
        <section className="hero" id="home">
          <div className="hero-background" />
          <div className="hero-overlay" />

          <div className="hero-content">
            {isTourist && user && (
              <p className="hero-greeting">Namaste, {user.full_name.split(' ')[0]} 🙏</p>
            )}
            <h1>
              Discover Nepal
              <br />
              with local people
              <br />
              and local services.
            </h1>

            <p className="hero-subtitle">
              {isTourist
                ? 'Search a city, temple or trek, then meet guides who speak your language.'
                : 'One app. One journey. One local network.'}
            </p>

            <form className="search-container" onSubmit={submitHeroSearch} role="search">
              <input
                type="search"
                value={heroQuery}
                onChange={(event) => setHeroQuery(event.target.value)}
                placeholder="Try Patan Durbar Square, Pokhara or trekking"
                aria-label="Search destinations in Nepal"
              />

              <button type="submit" className="search-button" aria-label="Search">
                <svg
                  width="14"
                  height="14"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="3"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <circle cx="11" cy="11" r="7" />
                  <path d="m20 20-4-4" />
                </svg>
              </button>
            </form>
          </div>
        </section>

        <section className="intro-section" id="explore">
          <div className="intro-left">
            <span className="section-label">YOUR JOURNEY STARTS HERE</span>
            <h2>
              Nepal is more than
              <br />
              <span>a destination.</span>
            </h2>
          </div>

          <div className="intro-right">
            <p>
              YatraOne connects travelers with local people and services across Nepal.
              From finding a guide in Kathmandu to discovering the trails of the Himalayas,
              everything you need for your journey is in one place.
            </p>

            <a href="#services" className="text-link">
              Explore what we offer
              <span>→</span>
            </a>
          </div>
        </section>

        <PopularDestinations navigate={navigate} />

        <StaysStrip navigate={navigate} />

        <TasteStrip navigate={navigate} />

        <StoriesStrip
          navigate={navigate}
          className="stories-strip--home"
          title="Must-visit places, and stories from the trail"
          subtitle="Guides to Nepal’s best-loved places, plus photos and stories shared by travelers."
        />

        <section className="services-section" id="services">
          <div className="section-heading">
            <div>
              <span className="section-label">ONE JOURNEY. MANY POSSIBILITIES.</span>
              <h2>
                Everything you need
                <br />
                <span>to experience Nepal.</span>
              </h2>
            </div>

            <p>
              From your first step in Kathmandu to the trails of the Himalayas, YatraOne helps
              you find the people and services that make your journey better.
            </p>
          </div>

          <div className="services-grid">
            {services.map((service) => (
              <article className="service-card" key={service.title}>
                <div className="service-top">
                  <div className="service-icon">{service.icon}</div>
                  <span className="service-number">0{services.indexOf(service) + 1}</span>
                </div>

                <h3>{service.title}</h3>
                <p>{service.description}</p>

                <div className="service-bottom">
                  <span>Explore</span>
                  <span className="service-arrow">→</span>
                </div>
              </article>
            ))}
          </div>
        </section>

        <section className="how-section" id="how-it-works">
          <div className="how-content">
            <span className="section-label">SIMPLE BY DESIGN</span>

            <h2>
              Your journey starts
              <br />
              <span>with one connection.</span>
            </h2>

            <p className="how-description">
              Discover local people, compare your options, connect with the right service
              and enjoy Nepal with confidence.
            </p>

            <div className="steps">
              <div className="step">
                <span className="step-number">01</span>
                <div>
                  <h3>Discover</h3>
                  <p>Find guides, services and experiences around your destination.</p>
                </div>
              </div>

              <div className="step">
                <span className="step-number">02</span>
                <div>
                  <h3>Connect</h3>
                  <p>Compare profiles, languages, ratings and services before choosing.</p>
                </div>
              </div>

              <div className="step">
                <span className="step-number">03</span>
                <div>
                  <h3>Experience</h3>
                  <p>Book directly and enjoy your journey with local connections.</p>
                </div>
              </div>
            </div>
          </div>

          <div className="how-visual">
            <div className="visual-card">
              <div className="visual-header">
                <span>YOUR JOURNEY</span>
                <span>Nepal</span>
              </div>

              <div className="journey-map">
                <div className="map-line" />
                <div className="map-point point-one">
                  <span />
                </div>
                <div className="map-point point-two">
                  <span />
                </div>
                <div className="map-point point-three">
                  <span />
                </div>

                <div className="map-label map-label-one">Kathmandu</div>
                <div className="map-label map-label-two">Pokhara</div>
                <div className="map-label map-label-three">Himalayas</div>
              </div>

              <div className="nearby-card">
                <div className="guide-avatar">🧭</div>
                <div className="guide-info">
                  <strong>Local guides near you</strong>
                  <span>Guides · porters · drivers</span>
                </div>
                <div className="available">Browse</div>
              </div>
            </div>
          </div>
        </section>

        <section className="trust-section">
          <div className="trust-inner">
            <div className="trust-icon">✓</div>

            <div>
              <span className="trust-label">BUILT AROUND TRUST</span>
              <h2>
                Meet the people
                <br />
                <span>behind your journey.</span>
              </h2>
            </div>

            <p>
              YatraOne is designed to make discovering local services simpler and more personal.
              Verification badges show only what has actually been checked.
            </p>
          </div>
        </section>

        <section className="final-section" id="about">
          <div className="final-background" />
          <div className="final-overlay" />

          <div className="final-content">
            <span className="section-label light">THE JOURNEY IS YOURS</span>

            <h2>
              Nepal is waiting.
              <br />
              <span>Let's make it unforgettable.</span>
            </h2>

            <p>One app. One journey. One local network.</p>

            <button
              className="final-button"
              onClick={(event) => {
                if (user) {
                  navigate(isTourist ? '/explore' : homeFor(user)!.path)
                  return
                }
                authTriggerRef.current = event.currentTarget
                setAuthOpen(true)
              }}
            >
              Start exploring
              <span>→</span>
            </button>
          </div>
        </section>
      </main>

      <footer className="footer">
        <div className="footer-cta">
          <div>
            <span className="footer-kicker">YOUR NEXT JOURNEY</span>
            <p>Find the local connection that makes Nepal feel closer.</p>
          </div>
          <button
            type="button"
            className="footer-cta-button"
            onClick={(event) => {
              if (user) {
                navigate(isTourist ? '/explore' : homeFor(user)!.path)
                return
              }
              authTriggerRef.current = event.currentTarget
              setAuthOpen(true)
            }}
          >
            {isTourist ? 'Explore Nepal' : homeFor(user)?.label ?? 'Get Started'}
            <span aria-hidden="true">→</span>
          </button>
        </div>

        <div className="footer-main">
          <div className="footer-brand">
            <Logo />
            <p>Connecting travelers with local people and services in Nepal.</p>
            <span className="footer-note">Made for journeys that matter.</span>
          </div>

          <div className="footer-column">
            <strong>Explore</strong>
            <a href="#home">Home</a>
            <a
              href="/explore"
              onClick={(event) => {
                event.preventDefault()
                navigate('/explore')
              }}
            >
              Explore Nepal
            </a>
            <a href="#services">Services</a>
          </div>

          <div className="footer-column">
            <strong>YatraOne</strong>
            <a href="#about">About</a>
            {!isTourist && (
              <a
                href="/guide/signup"
                onClick={(event) => {
                  event.preventDefault()
                  navigate('/guide/signup')
                }}
              >
                Join as a guide
              </a>
            )}
            <a href="/">Contact</a>
          </div>

          <div className="footer-column">
            <strong>Follow</strong>
            <a href="/">Instagram</a>
            <a href="/">Facebook</a>
            <a href="/">LinkedIn</a>
          </div>
        </div>

        <div className="footer-bottom">
          <span>© 2026 YatraOne. All rights reserved.</span>
          <span className="footer-bottom-end">
            Nepal · Built for the world
            <a
              href="/credits"
              className="footer-staff-link"
              onClick={(event) => {
                event.preventDefault()
                navigate('/credits')
              }}
            >
              Photo credits
            </a>
            <a
              href="/admin"
              className="footer-staff-link"
              onClick={(event) => {
                event.preventDefault()
                navigate('/admin')
              }}
            >
              Staff sign-in
            </a>
          </span>
        </div>
      </footer>
      <AuthModal
        isOpen={authOpen}
        navigate={navigate}
        initialRole={
          roleAuthRoute ? (roleAuthRoute[1] as 'tourist' | 'guide' | 'storyteller') : undefined
        }
        initialMode={authMode === 'login' ? 'login' : authMode === 'signup' ? 'signup' : undefined}
        initialEmail={prefilledEmail}
        onClose={() => {
          setAuthOpen(false)
          if (isAuthPath(path)) {
            navigate('/')
          }
          window.requestAnimationFrame(() => {
            const trigger = authTriggerRef.current
              ?? document.querySelector<HTMLButtonElement>('.site-header-cta')
            trigger?.focus()
          })
        }}
        onAuthenticated={(profile) => {
          setAuthOpen(false)
          navigate(landingPathFor(profile))
          window.scrollTo({ top: 0 })
        }}
        onLogout={() => {
          logout()
          setAuthOpen(false)
          navigate('/')
        }}
        user={user}
      />
    </div>
  )
}

export default App