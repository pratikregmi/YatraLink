import './logo.css'

export type LogoVariant = 'pin' | 'tile'

type LogoProps = {
  /** 'pin' is the current brand mark; 'tile' is the alternate square mark, kept for later. */
  variant?: LogoVariant
  /** Use 'light' on dark backgrounds. */
  tone?: 'default' | 'light'
  onClick?: () => void
  className?: string
}

// Change this one value to switch the logo across the whole app.
export const DEFAULT_LOGO_VARIANT: LogoVariant = 'pin'

export function Logo({ variant = DEFAULT_LOGO_VARIANT, tone = 'default', onClick, className = '' }: LogoProps) {
  const classes = `brand-logo brand-logo--${variant} brand-logo--${tone} ${className}`.trim()
  const content = (
    <>
      {variant === 'pin' ? (
        <span className="brand-logo-pin-mark" aria-hidden="true">
          <span className="brand-logo-y">Y</span>
          <span className="brand-logo-dot" />
        </span>
      ) : (
        <span className="brand-logo-tile-mark" aria-hidden="true">Y</span>
      )}
      <span className="brand-logo-text">
        Yatra<span>Link</span>
      </span>
    </>
  )

  return (
    <a
      href="/"
      className={classes}
      aria-label="YatraLink home"
      onClick={(event) => {
        if (!onClick) return
        event.preventDefault()
        onClick()
      }}
    >
      {content}
    </a>
  )
}
