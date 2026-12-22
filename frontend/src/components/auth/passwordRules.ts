// Mirrors backend/app/application/password_policy.py
const PASSWORD_SYMBOLS = '!@#$%^&*()_+-=[]{}|;:,.<>?~'

export const passwordRules = [
  { key: 'length', label: '8+ characters', test: (value: string) => value.length >= 8 },
  { key: 'upper', label: 'One uppercase letter', test: (value: string) => /[A-Z]/.test(value) },
  { key: 'number', label: 'One number', test: (value: string) => /\d/.test(value) },
  { key: 'symbol', label: 'One symbol', test: (value: string) => [...value].some((char) => PASSWORD_SYMBOLS.includes(char)) },
]

export function isStrongPassword(value: string) {
  return passwordRules.every((rule) => rule.test(value))
}
