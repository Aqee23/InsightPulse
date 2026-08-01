import { Component, type ErrorInfo, type ReactNode } from 'react'
import { Button } from '@/components/ui/button'

/**
 * Presentational error state, shared by the class ErrorBoundary (below) and the
 * router's RouteErrorBoundary. Keeps a single, on-brand recovery UI.
 */
export function ErrorState({
  title = 'Something went wrong',
  description = 'An unexpected error occurred. Try reloading the page.',
  onReset,
  resetLabel = 'Reload page',
}: {
  title?: string
  description?: string
  onReset?: () => void
  resetLabel?: string
}) {
  return (
    <div className="flex min-h-[60vh] flex-col items-center justify-center gap-4 px-4 text-center">
      <div className="space-y-2">
        <h1 className="text-xl font-semibold tracking-tight">{title}</h1>
        <p className="mx-auto max-w-md text-sm text-muted-foreground">
          {description}
        </p>
      </div>
      <Button onClick={onReset ?? (() => window.location.reload())}>
        {resetLabel}
      </Button>
    </div>
  )
}

interface Props {
  children: ReactNode
}

interface State {
  hasError: boolean
}

/**
 * Catch-all React error boundary. In a data-router app react-router handles
 * errors thrown *inside* routes (see RouteErrorBoundary); this guards the tree
 * above/around the router (e.g. the providers) so a render crash there shows a
 * recovery UI instead of a blank white screen.
 */
export class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false }

  static getDerivedStateFromError(): State {
    return { hasError: true }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    // Surface for debugging; a production app would forward to a reporter.
    console.error('Uncaught render error:', error, info)
  }

  render(): ReactNode {
    if (this.state.hasError) {
      return <ErrorState />
    }
    return this.props.children
  }
}
