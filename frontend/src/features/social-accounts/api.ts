import { apiClient } from '@/lib/api-client'
import type {
  SocialAccount,
  SocialAccountCreateInput,
  SocialAccountUpdateInput,
  SyncResult,
} from './types'

const BASE = '/api/v1/social-accounts'

export async function listSocialAccounts(
  competitorId: number,
): Promise<SocialAccount[]> {
  const { data } = await apiClient.get<SocialAccount[]>(BASE, {
    params: { competitor_id: competitorId },
  })
  return data
}

/** All of the current user's accounts across every competitor. */
export async function listAllSocialAccounts(): Promise<SocialAccount[]> {
  const { data } = await apiClient.get<SocialAccount[]>(BASE)
  return data
}

export async function getSocialAccount(id: number): Promise<SocialAccount> {
  const { data } = await apiClient.get<SocialAccount>(`${BASE}/${id}`)
  return data
}

export async function createSocialAccount(
  input: SocialAccountCreateInput,
): Promise<SocialAccount> {
  const { data } = await apiClient.post<SocialAccount>(BASE, input)
  return data
}

export async function updateSocialAccount(
  id: number,
  input: SocialAccountUpdateInput,
): Promise<SocialAccount> {
  const { data } = await apiClient.put<SocialAccount>(`${BASE}/${id}`, input)
  return data
}

export async function deleteSocialAccount(id: number): Promise<void> {
  await apiClient.delete(`${BASE}/${id}`)
}

export async function syncSocialAccount(id: number): Promise<SyncResult> {
  // A live scrape can take 60-90s, so override the client's default 15s timeout
  // for this request only (2 min) — otherwise the UI aborts before the sync
  // finishes even though the backend completes it.
  const { data } = await apiClient.post<SyncResult>(`${BASE}/${id}/sync`, null, {
    timeout: 120_000,
  })
  return data
}
