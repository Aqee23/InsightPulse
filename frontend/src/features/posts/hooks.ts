import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { getPost, listAllPosts, listPosts } from './api'
import type { PostListParams } from './types'

export const postKeys = {
  all: ['posts'] as const,
  list: (accountId: number, params: PostListParams) =>
    ['posts', accountId, params] as const,
  allList: (params: PostListParams) => ['posts', 'all', params] as const,
  detail: (postId: number) => ['posts', 'detail', postId] as const,
}

export function usePosts(accountId: number, params: PostListParams) {
  return useQuery({
    queryKey: postKeys.list(accountId, params),
    queryFn: () => listPosts(accountId, params),
    placeholderData: keepPreviousData,
    enabled: Number.isFinite(accountId),
  })
}

/** All the user's posts across accounts (top-level Posts page). */
export function useAllPosts(params: PostListParams) {
  return useQuery({
    queryKey: postKeys.allList(params),
    queryFn: () => listAllPosts(params),
    placeholderData: keepPreviousData,
  })
}

export function usePost(postId: number) {
  return useQuery({
    queryKey: postKeys.detail(postId),
    queryFn: () => getPost(postId),
    enabled: Number.isFinite(postId),
  })
}
