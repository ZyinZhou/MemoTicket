const PROFILE_KEY = 'memoticket_profile_cache'

export function getCachedProfile() {
  try {
    return JSON.parse(localStorage.getItem(PROFILE_KEY) || 'null')
  } catch {
    return null
  }
}

export const PROFILE_UPDATED_EVENT = 'memoticket:profile-updated'
export const MESSAGES_UPDATED_EVENT = 'memoticket:messages-updated'

export function setCachedProfile(profile) {
  if (!profile) return
  localStorage.setItem(PROFILE_KEY, JSON.stringify({
    username: profile.username || '',
    nickname: profile.nickname || '',
    bio: profile.bio || '',
    avatar: profile.avatar || profile.avatar_url || '',
    interests: Array.isArray(profile.interests) ? profile.interests : []
  }))
  window.dispatchEvent(new Event(PROFILE_UPDATED_EVENT))
}

export function clearCachedProfile() {
  localStorage.removeItem(PROFILE_KEY)
}

export function displayName() {
  const p = getCachedProfile()
  if (p?.nickname) return p.nickname
  if (p?.username) return p.username
  const uid = localStorage.getItem('user_id')
  return uid ? `用户${uid}` : '用户'
}

export function avatarText() {
  const name = displayName()
  return (name || '我').slice(0, 1)
}

export function avatarUrl() {
  const p = getCachedProfile()
  return p?.avatar || ''
}
