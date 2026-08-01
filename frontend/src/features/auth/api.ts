import { apiClient } from '@/lib/api-client'
import type { AuthUser, TokenResponse } from './types'

export async function login(
  email: string,
  password: string,
): Promise<TokenResponse> {
  const { data } = await apiClient.post<TokenResponse>('/api/v1/auth/login', {
    email,
    password,
  })
  return data
}

export async function register(
  fullName: string,
  email: string,
  password: string,
): Promise<AuthUser> {
  const { data } = await apiClient.post<AuthUser>('/api/v1/auth/register', {
    full_name: fullName,
    email,
    password,
  })
  return data
}

export async function fetchMe(): Promise<AuthUser> {
  const { data } = await apiClient.get<AuthUser>('/api/v1/auth/me')
  return data
}
