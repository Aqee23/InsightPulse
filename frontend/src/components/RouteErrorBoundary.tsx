import { isRouteErrorResponse, useRouteError } from 'react-router'
import { ErrorState } from '@/components/ErrorBoundary'

/**
 * Router-level error UI, wired as the root route's `errorElement`. React-router
 * routes any error thrown while rendering/loading a route here — including a
 * failed lazy chunk download (relevant now that routes are code-split) — so the
 * user gets a friendly recovery screen instead of react-router's default page.
 */
export function RouteErrorBoundary() {
  const error = useRouteError()

  let description =
    'An unexpected error occurred while loading this page. Try reloading.'
  if (isRouteErrorResponse(error)) {
    description = `${error.status} ${error.statusText}`
  } else if (error instanceof Error && error.message) {
    description = error.message
  }

  return (
    <ErrorState
      description={description}
      onReset={() => window.location.reload()}
    />
  )
}
