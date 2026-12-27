import { useEffect, useRef, useState } from 'react'

import type { UserResponse } from '../../lib/api'
import { useAuth } from '../../lib/auth'

type MenuLink = { label: string; path: string }

const ROLE_LABELS: Record<string, string> = {
  TOURIST: 'Traveler',
  LOCAL_GUIDE: 'Local guide',
  PROVIDER: 'Local guide',
  ADMIN: 'Admin',
  BLOGGER: 'Storyteller',
}

function linksFor(role: string): MenuLink[] {
  if (role === 'ADMIN') return [{ label: 'Admin dashboard', path: '/admin' }]
  if (role === 'BLOGGER') {
    return [
      { label: 'My stories', path: '/blogger' },
      { label: 'Write a story', path: '/blogger/new' },
      { label: 'Read all stories', path: '/blogs' },
    ]
  }
  if (role === 'LOCAL_GUIDE' || role === 'PROVIDER') {
    return [
      { label: 'Guide dashboard', path: '/guide' },
      { label: 'Messages', path: '/messages' },
      { label: 'My stories', path: '/blogger' },
      { label: 'Account settings', path: '/account' },
    ]
  }
  return [
    { label: 'My trips', path: '/trips' },
    { label: 'Messages', path: '/messages' },
    { label: 'My stories', path: '/blogger' },
    { label: 'My account', path: '/account' },
  ]
}

function initials(name: string) {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  const letters = parts.length > 1 ? parts[0][0] + parts[parts.length - 1][0] : (parts[0] ?? '?').slice(0, 2)
  return letters.toUpperCase()
}

type AccountMenuProps = {
  user: UserResponse
  navigate: (path: string) => void
}

/** Small avatar button with a dropdown: who you are, where to go, and log out. */
export function AccountMenu({ user, navigate }: AccountMenuProps) {
  const { logout } = useAuth()
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const rootRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!open) return
    const onPointer = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false)
    }
    const onKey = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setOpen(false)
    }
    document.addEventListener('pointerdown', onPointer)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('pointerdown', onPointer)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const go = (path: string) => {
    setOpen(false)
    navigate(path)
    window.scrollTo({ top: 0 })
  }

  const signOut = async () => {
    setBusy(true)
    try {
      await logout()
    } finally {
      setBusy(false)
      setOpen(false)
      navigate('/')
      window.scrollTo({ top: 0 })
    }
  }

  const firstName = user.full_name.trim().split(/\s+/)[0] || 'Account'
  const roleClass =
    user.role === 'ADMIN'
      ? ' account-menu--admin'
      : user.role === 'BLOGGER'
        ? ' account-menu--storyteller'
        : user.role === 'TOURIST'
          ? ''
          : ' account-menu--guide'

  return (
    <div className={`account-menu${roleClass}`} ref={rootRef}>
      <button
        type="button"
        className="account-menu-trigger"
        aria-haspopup="menu"
        aria-expanded={open}
        onClick={() => setOpen((current) => !current)}
      >
        <span className="account-avatar" aria-hidden="true">{initials(user.full_name)}</span>
        <span className="account-menu-name">{firstName}</span>
        <svg className="account-menu-caret" viewBox="0 0 12 12" aria-hidden="true">
          <path d="M3 4.5 6 7.5 9 4.5" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
        </svg>
      </button>

      {open && (
        <div className="account-menu-panel" role="menu">
          <div className="account-menu-who">
            <strong>{user.full_name}</strong>
            <span>{user.email}</span>
            <em className="account-role">{ROLE_LABELS[user.role] ?? 'Member'}</em>
          </div>
          {linksFor(user.role).map((link) => (
            <button key={link.path} type="button" role="menuitem" onClick={() => go(link.path)}>
              {link.label}
            </button>
          ))}
          <hr />
          <button type="button" role="menuitem" className="account-menu-logout" onClick={signOut} disabled={busy}>
            {busy ? 'Logging out…' : 'Log out'}
          </button>
        </div>
      )}
    </div>
  )
}
