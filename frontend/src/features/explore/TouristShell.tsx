import type { ReactNode } from 'react'

import { Logo } from '../../components/brand/Logo'
import { SiteHeader, type HeaderSection } from '../../components/layout/SiteHeader'
import { OfflineBanner } from '../../components/offline/OfflineBanner'
import './explore.css'

type TouristShellProps = {
  navigate: (path: string) => void
  onRequireLogin: () => void
  active?: HeaderSection
  /** 'paper' gives the page the warm guidebook background. */
  tone?: 'default' | 'paper'
  children: ReactNode
}

export function TouristShell({ navigate, onRequireLogin, active = 'none', tone = 'default', children }: TouristShellProps) {
  const go = (path: string) => {
    navigate(path)
    window.scrollTo({ top: 0 })
  }

  return (
    <div className={tone === 'paper' ? 'tourist-shell tourist-shell--paper' : 'tourist-shell'}>
      <OfflineBanner />
      <SiteHeader navigate={navigate} active={active} onGetStarted={onRequireLogin} placement="sticky" />

      <div className="tourist-content">{children}</div>

      <footer className="tourist-footer">
        <Logo onClick={() => go('/')} />
        <span>Travel details are general guidance. Check current conditions, permits and fees before you go.</span>
        <span className="tourist-footer-end">
          © 2026 YatraOne
          <button type="button" className="tourist-staff-link" onClick={() => go('/safety')}>
            Safety and emergency
          </button>
          <button type="button" className="tourist-staff-link" onClick={() => go('/credits')}>
            Photo credits
          </button>
          <button type="button" className="tourist-staff-link" onClick={() => go('/admin')}>
            Staff sign-in
          </button>
        </span>
      </footer>
    </div>
  )
}
