import { apiClient } from '@/lib/api-client'
import type { Post, PostListParams, PostPage } from './types'

export async function listPosts(
  accountId: number,
  params: PostListParams = {},
): Promise<PostPage> {
  const { data } = await apiClient.get<PostPage>(
    `/api/v1/social-accounts/${accountId}/posts`,
    { params },
  )
  return data
}

/** Top-level: all the user's collected posts across accounts. */
export async function listAllPosts(
  params: PostListParams = {},
): Promise<PostPage> {
  const { data } = await apiClient.get<PostPage>('/api/v1/posts', { params })
  return data
}

export async function getPost(postId: number): Promise<Post> {
  const { data } = await apiClient.get<Post>(`/api/v1/posts/${postId}`)
  return data
}
