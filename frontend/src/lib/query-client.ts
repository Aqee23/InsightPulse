import { QueryClient } from '@tanstack/react-query'

/**
 * Single shared QueryClient for the whole app.
 *
 * Defaults chosen for an analytics dashboard:
 * - staleTime 60s   → data stays "fresh" for a minute, avoiding refetch storms.
 * - gcTime 5min     → unused cached data is garbage-collected after 5 minutes.
 * - retry 1         → transient failures are retried once before surfacing.
 * - refetchOnWindowFocus false → don't refetch every time the tab regains focus.
 */
export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 60_000,
      gcTime: 5 * 60_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
})
