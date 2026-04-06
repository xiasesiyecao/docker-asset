import axios from 'axios'
import { clearAuthSession, getAuthSession } from '../auth'

interface ApiResponse<T> {
  success: boolean
  data: T
  message: string
}

const http = axios.create({
  baseURL: '/',
  timeout: 10000
})

http.interceptors.request.use((config) => {
  const session = getAuthSession()
  if (session?.token) {
    config.headers.Authorization = `Bearer ${session.token}`
  }
  return config
})

http.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      clearAuthSession()
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  }
)

export async function unwrap<T>(promise: Promise<{ data: ApiResponse<T> }>) {
  const response = await promise
  return response.data.data
}

export default http
