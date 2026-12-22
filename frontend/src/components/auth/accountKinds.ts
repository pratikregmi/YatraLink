/** The account types a visitor can sign up or log in as. */
export type AccountKind = 'tourist' | 'guide' | 'storyteller'

export const ACCOUNT_KIND_ROLES = {
  tourist: 'TOURIST',
  guide: 'LOCAL_GUIDE',
  storyteller: 'BLOGGER',
} as const
