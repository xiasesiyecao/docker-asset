import http, { unwrap } from './http'
import type { AuthSession } from '../auth'

export interface LoginPayload {
  username: string
  password: string
}

export function login(payload: LoginPayload) {
  return unwrap<AuthSession>(http.post('/api/auth/login', payload))
}

