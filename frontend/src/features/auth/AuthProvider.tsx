import { useCallback, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { setUnauthorizedHandler } from '@/lib/api-client'
import { clearTokens, getAccessToken, setTokens } from '@/lib/auth-storage'
import { fetchMe, login as loginApi, register as registerApi } from './api'
import { AuthContext } from './auth-context'
import type { AuthUser } from './types'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(() => getAccessToken())
  const [user, setUser] = useState<AuthUser | null>(null)

  const logout = useCallback(() => {
    clearTokens()
    setToken(null)
    setUser(null)
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const tokens = await loginApi(email, password)
    setTokens(tokens.access_token, tokens.refresh_token)
    setToken(tokens.access_token)
    setUser(await fetchMe())
  }, [])

  const register = useCallback(
    async (fullName: string, email: string, password: string) => {
      // Register the account, then sign in with the same credentials.
      await registerApi(fullName, email, password)
      await login(email, password)
    },
    [login],
  )

  // Let the Axios layer sign the user out when the API returns 401.
  useEffect(() => {
    setUnauthorizedHandler(logout)
  }, [logout])

  // On reload (token in storage but no user yet), restore the profile.
  useEffect(() => {
    if (token && !user) {
      fetchMe()
        .then(setUser)
        .catch(() => logout())
    }
  }, [token, user, logout])

  return (
    <AuthContext.Provider
      value={{ isAuthenticated: Boolean(token), user, login, register, logout }}
    >
      {children}
    </AuthContext.Provider>
  )
}
