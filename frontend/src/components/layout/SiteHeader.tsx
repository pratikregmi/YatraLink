import { useState } from 'react'

import { AccountMenu } from './AccountMenu'
import { useAuth } from '../../lib/auth'
import { canUseMessages, useUnreadMessages } from '../../features/messages/api'
import '../../features/messages/messages.css'
import { Logo } from '../brand/Logo'
import './site-header.css'

export type HeaderSection = 'home' | 'explore' | 'experiences' | 'stays' | 'rentals' | 'food' | 'cultures' | 'blogs' | 'blogger' | 'trips' | 'guide' | 'admin' | 'messages' | 'none'

type SiteHeaderProps = {
  navigate: (path: string) => void
  active?: HeaderSection
  /** Called when a signed-out visitor presses the main button. */
  onGetStarted: (trigger: HTMLButtonElement) => void
  /** 'overlay' sits on top of the home hero; 'sticky' stays pinned on inner pages. */
  placement?: 'overlay' | 'sticky'
}

type NavItem = { label: string; section?: HeaderSection; path?: string; anchor?: string; badge?: number }

export function SiteHeader({ navigate, active = 'none', onGetStarted, placement = 'sticky' }: SiteHeaderProps) {
  const { user } = useAuth()
  const [open, setOpen] = useState(false)
  const role = user?.role
  const unread = useUnreadMessages(role)

  const items: NavItem[] = [
    { label: 'Home', section: 'home', path: '/' },
    { label: 'Explore Nepal', section: 'explore', path: '/explore' },
    { label: 'Experiences', section: 'experiences', path: '/experiences' },
    { label: 'Stays', section: 'stays', path: '/stays' },
    { label: 'Rentals', section: 'rentals', path: '/rentals' },
    { label: 'Food', section: 'food', path: '/food' },
    { label: 'Culture', section: 'cultures', path: '/cultures' },
    { label: 'Stories', section: 'blogs', path: '/blogs' },
    ...(role === 'TOURIST'
      ? [{ label: 'My trips', section: 'trips' as const, path: '/trips' }]
      : role === 'LOCAL_GUIDE' || role === 'PROVIDER'
        ? [{ label: 'Dashboard', section: 'guide' as const, path: '/guide' }]
        : role === 'ADMIN'
          ? [{ label: 'Admin', section: 'admin' as const, path: '/admin' }]
          : role === 'BLOGGER'
            ? [{ label: 'My stories', section: 'blogger' as const, path: '/blogger' }]
            : [{ label: 'Destinations', anchor: 'destinations' }]),
    ...(canUseMessages(role) ? [{ label: 'Messages', section: 'messages' as const, path: '/messages', badge: unread }] : []),
    { label: 'About', anchor: 'about' },
  ]

  const go = (item: NavItem) => {
    setOpen(false)
    if (item.path) {
      navigate(item.path)
      window.scrollTo({ top: 0 })
      return
    }
    if (!item.anchor) return
    const scroll = () => document.getElementById(item.anchor!)?.scrollIntoView({ behavior: 'smooth' })
    if (window.location.pathname === '/') {
      scroll()
    } else {
      navigate('/')
      window.setTimeout(scroll, 80)
    }
  }

  return (
    <header className={`site-header site-header--${placement}`}>
      <Logo onClick={() => go({ label: 'Home', path: '/' })} />

      <nav id="site-navigation" className={`site-nav${open ? ' site-nav--open' : ''}`} aria-label="Main">
        {items.map((item) => (
          <a
            key={item.label}
            href={item.path ?? `/#${item.anchor}`}
            className={item.section && item.section === active ? 'is-active' : undefined}
            aria-current={item.section && item.section === active ? 'page' : undefined}
            onClick={(event) => {
              event.preventDefault()
              go(item)
            }}
          >
            {item.label}
            {item.badge ? (
              <span className="nav-badge" aria-label={`${item.badge} unread`}>
                {item.badge > 99 ? '99+' : item.badge}
              </span>
            ) : null}
          </a>
        ))}
      </nav>

      <div className="site-header-end">
        {user ? (
          <AccountMenu user={user} navigate={navigate} />
        ) : (
          <button
            type="button"
            className="site-header-cta"
            onClick={(event) => {
              setOpen(false)
              onGetStarted(event.currentTarget)
            }}
          >
            Get started
          </button>
        )}
        <button
          type="button"
          className={`site-nav-toggle${open ? ' site-nav-toggle--open' : ''}`}
          aria-label={open ? 'Close menu' : 'Open menu'}
          aria-expanded={open}
          aria-controls="site-navigation"
          onClick={() => setOpen((current) => !current)}
        >
          <span />
          <span />
          <span />
        </button>
      </div>
    </header>
  )
}
