const VIEW_TAGS: Record<string, { label: string; title: string; modifier: string }> = {
  TOURIST: { label: 'Tourist view', title: 'You are browsing as a traveler', modifier: '' },
  LOCAL_GUIDE: { label: 'Guide view', title: 'You are signed in as a local guide', modifier: ' view-tag--guide' },
  PROVIDER: { label: 'Guide view', title: 'You are signed in as a provider', modifier: ' view-tag--guide' },
  ADMIN: { label: 'Admin view', title: 'You are signed in as an administrator', modifier: ' view-tag--admin' },
}

export function ViewTag({ role }: { role: string }) {
  const tag = VIEW_TAGS[role] ?? VIEW_TAGS.TOURIST
  return (
    <span className={`view-tag${tag.modifier}`} title={tag.title}>
      <span aria-hidden="true" className="view-tag-dot" />
      {tag.label}
    </span>
  )
}
