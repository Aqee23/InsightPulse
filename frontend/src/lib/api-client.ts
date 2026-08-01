import axios from 'axios'
import { getAccessToken } from '@/lib/auth-storage'

/**
 * Central Axios instance used for every call to the backend API.
 * baseURL comes from VITE_API_URL (see .env), defaulting to the local backend.
 */
export const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8010',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 15_000,
})

// Handler invoked when the API returns 401 — the AuthProvider registers a
// logout here so an expired/invalid token cleanly signs the user out.
let onUnauthorized: (() => void) | null = null

export function setUnauthorizedHandler(handler: () => void): void {
  onUnauthorized = handler
}

// Request interceptor — attach the Bearer access token when present.
apiClient.interceptors.request.use((config) => {
  const token = getAccessToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Response interceptor — sign out on 401 (expired/invalid token).
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      onUnauthorized?.()
    }
    return Promise.reject(error)
  },
)
