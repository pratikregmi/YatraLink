import type { AccountKind } from './accountKinds'
import type { AuthMode } from './TouristAuth'

type RoleSelectionProps = {
  mode: AuthMode
  onModeChange: (mode: AuthMode) => void
  onSelect: (kind: AccountKind) => void
}

type RoleOption = {
  key: string
  icon: string
  title: string
  description: string
}

const availableRoles: (RoleOption & { key: AccountKind })[] = [
  {
    key: 'tourist',
    icon: '🌍',
    title: 'Tourist',
    description: 'Discover Nepal, find local guides, transport and experiences.',
  },
  {
    key: 'guide',
    icon: '🧭',
    title: 'Local Guide',
    description: 'Share local knowledge and help travelers plan their route.',
  },
  {
    key: 'storyteller',
    icon: '✍️',
    title: 'Storyteller',
    description: 'Write travel stories and share your photos and videos from Nepal.',
  },
]

const comingSoonRoles: RoleOption[] = [
  {
    key: 'sherpa',
    icon: '⛰️',
    title: 'Trekking & Sherpa',
    description: 'Offer expedition support, routes and high-altitude guidance.',
  },
  {
    key: 'transport',
    icon: '🚐',
    title: 'Transport Provider',
    description: 'Connect travelers with reliable local rides and routes.',
  },
  {
    key: 'experience',
    icon: '✨',
    title: 'Experience Provider',
    description: 'Promote local experiences, adventures and cultural moments.',
  },
]

export function RoleSelection({ mode, onModeChange, onSelect }: RoleSelectionProps) {
  const isLogin = mode === 'login'

  return (
    <div className="auth-role-screen">
      <div className="auth-header-block">
        <span className="auth-role-kicker">{isLogin ? 'WELCOME BACK' : 'YOUR YATRALINK ACCOUNT'}</span>
        <h2 id="auth-modal-title" className="auth-heading">
          {isLogin ? 'Log in to YatraLink' : 'Choose your experience'}
        </h2>
        <p id="auth-modal-description" className="auth-subtitle">
          {isLogin
            ? 'Choose the account type you signed up with.'
            : "Pick the option that best describes how you'll use YatraLink."}
        </p>
      </div>

      <div className="auth-role-grid">
        {availableRoles.map((role) => (
          <button
            key={role.key}
            type="button"
            className="auth-role-card auth-role-card--tourist"
            onClick={() => onSelect(role.key)}
          >
            <div className="auth-role-header">
              <span className="auth-role-icon">{role.icon}</span>
              {!isLogin && <span className="auth-role-status auth-role-status--available">AVAILABLE</span>}
            </div>

            <div className="auth-role-body">
              <h3>{role.title}</h3>
              <p>{role.description}</p>
            </div>

            <div className="auth-role-footer">
              <span>{isLogin ? `Log in as ${role.title}` : 'Continue'}</span>
              <span className="auth-role-arrow">→</span>
            </div>
          </button>
        ))}

        {!isLogin && comingSoonRoles.map((role) => (
          <button
            key={role.key}
            type="button"
            className="auth-role-card auth-role-card--disabled"
            disabled
            aria-disabled="true"
            title="Coming soon"
          >
            <div className="auth-role-header">
              <span className="auth-role-icon auth-role-icon--muted">{role.icon}</span>
              <span className="auth-role-status auth-role-status--disabled">COMING SOON</span>
            </div>

            <div className="auth-role-body">
              <h3>{role.title}</h3>
              <p>{role.description}</p>
            </div>

            <div className="auth-role-footer auth-role-footer--disabled">
              <span>Unavailable</span>
              <span className="auth-role-arrow">→</span>
            </div>
          </button>
        ))}
      </div>

      <p className="auth-switch-mode">
        {isLogin ? 'New to YatraLink?' : 'Already have an account?'}{' '}
        <button type="button" className="auth-text-button" onClick={() => onModeChange(isLogin ? 'signup' : 'login')}>
          {isLogin ? 'Create an account' : 'Log in'}
        </button>
      </p>
    </div>
  )
}
