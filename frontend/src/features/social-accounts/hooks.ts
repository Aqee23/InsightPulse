import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  createSocialAccount,
  deleteSocialAccount,
  getSocialAccount,
  listAllSocialAccounts,
  listSocialAccounts,
  syncSocialAccount,
  updateSocialAccount,
} from './api'
import type {
  SocialAccountCreateInput,
  SocialAccountUpdateInput,
} from './types'

export const socialAccountKeys = {
  all: ['social-accounts'] as const,
  list: (competitorId: number) =>
    ['social-accounts', 'list', competitorId] as const,
  detail: (id: number) => ['social-accounts', 'detail', id] as const,
}

export function useSocialAccounts(competitorId: number) {
  return useQuery({
    queryKey: socialAccountKeys.list(competitorId),
    queryFn: () => listSocialAccounts(competitorId),
    enabled: Number.isFinite(competitorId),
  })
}

/** All of the user's accounts across competitors (top-level table). */
export function useAllSocialAccounts() {
  return useQuery({
    queryKey: [...socialAccountKeys.all, 'list', 'all'] as const,
    queryFn: listAllSocialAccounts,
  })
}

export function useSocialAccount(id: number) {
  return useQuery({
    queryKey: socialAccountKeys.detail(id),
    queryFn: () => getSocialAccount(id),
    enabled: Number.isFinite(id),
  })
}

export function useCreateSocialAccount() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (input: SocialAccountCreateInput) => createSocialAccount(input),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: socialAccountKeys.all }),
  })
}

export function useUpdateSocialAccount() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (vars: { id: number; input: SocialAccountUpdateInput }) =>
      updateSocialAccount(vars.id, vars.input),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: socialAccountKeys.all }),
  })
}

export function useDeleteSocialAccount() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => deleteSocialAccount(id),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: socialAccountKeys.all }),
  })
}

export function useSyncSocialAccount() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => syncSocialAccount(id),
    onSuccess: () => {
      // Refresh both the account (metrics/last_sync) and its posts.
      queryClient.invalidateQueries({ queryKey: socialAccountKeys.all })
      queryClient.invalidateQueries({ queryKey: ['posts'] })
    },
  })
}
