import axios from 'axios'
import { apiClient } from '@/lib/api-client'
import type {
  Analysis,
  AnalysisHistoryParams,
  AnalysisPage,
  BatchRunResult,
} from './types'

const BASE = '/api/v1/analysis'

export async function runAnalysis(
  postId: number,
  force = false,
): Promise<Analysis> {
  const { data } = await apiClient.post<Analysis>(
    `${BASE}/run/${postId}`,
    null,
    { params: { force } },
  )
  return data
}

/** Returns null when the post has no analysis yet (404), instead of throwing. */
export async function getAnalysis(postId: number): Promise<Analysis | null> {
  try {
    const { data } = await apiClient.get<Analysis>(`${BASE}/${postId}`)
    return data
  } catch (err) {
    if (axios.isAxiosError(err) && err.response?.status === 404) return null
    throw err
  }
}

export async function runAllAnalysis(
  competitorId: number,
): Promise<BatchRunResult> {
  const { data } = await apiClient.post<BatchRunResult>(
    `${BASE}/run-all/${competitorId}`,
  )
  return data
}

export async function listAnalysisHistory(
  params: AnalysisHistoryParams = {},
): Promise<AnalysisPage> {
  const { data } = await apiClient.get<AnalysisPage>(`${BASE}/history`, {
    params,
  })
  return data
}
