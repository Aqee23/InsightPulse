import { AxiosError } from 'axios'

/** The consistent error envelope returned by the backend. */
interface ApiErrorBody {
  error?: {
    code?: string
    message?: string
    details?: Array<{ field?: string; message?: string }> | null
  }
}

/**
 * Extract a human-readable message from an API error.
 * Prefers the first field-level validation detail, then the top-level message.
 */
export function getApiErrorMessage(
  error: unknown,
  fallback = 'Something went wrong',
): string {
  if (error instanceof AxiosError) {
    const body = error.response?.data as ApiErrorBody | undefined
    const apiError = body?.error
    if (apiError?.details && apiError.details.length > 0) {
      const first = apiError.details[0]
      return first.field
        ? `${first.field}: ${first.message}`
        : (first.message ?? fallback)
    }
    if (apiError?.message) {
      return apiError.message
    }
  }
  return fallback
}
