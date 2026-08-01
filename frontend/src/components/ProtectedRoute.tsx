import { Navigate, Outlet } from 'react-router'
import { useAuth } from '@/features/auth/use-auth'

/**
 * Guards nested routes: renders them only when authenticated, otherwise
 * redirects to the login page.
 */
export default function ProtectedRoute() {
  const { isAuthenticated } = useAuth()

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />
  }

  return <Outlet />
}
