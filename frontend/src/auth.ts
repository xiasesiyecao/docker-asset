import { ref } from 'vue'

export interface AuthUser {
  username: string
  displayName: string
}

export interface AuthSession {
  token: string
  user: AuthUser
}

const STORAGE_KEY = 'docker-asset-auth-session'

function readStoredSession(): AuthSession | null {
  const raw = localStorage.getItem(STORAGE_KEY)
  if (!raw) {
    return null
  }
  try {
    return JSON.parse(raw) as AuthSession
  } catch {
    localStorage.removeItem(STORAGE_KEY)
    return null
  }
}

export const authSession = ref<AuthSession | null>(readStoredSession())

export function getAuthSession() {
  return authSession.value
}

export function isAuthenticated() {
  return Boolean(authSession.value?.token)
}

export function setAuthSession(session: AuthSession) {
  authSession.value = session
  localStorage.setItem(STORAGE_KEY, JSON.stringify(session))
}

export function clearAuthSession() {
  authSession.value = null
  localStorage.removeItem(STORAGE_KEY)
}

