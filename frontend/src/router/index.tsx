/* eslint-disable react-refresh/only-export-components --
   Route-config module: it intentionally defines lazy route components and
   exports the router (a non-component). Fast Refresh's single-export rule does
   not apply to a routing table. */
import { lazy, Suspense } from 'react'
import { createBrowserRouter, Navigate, Outlet } from 'react-router'
import ProtectedRoute from '@/components/ProtectedRoute'
import { RouteErrorBoundary } from '@/components/RouteErrorBoundary'
import DashboardLayout from '@/layouts/DashboardLayout'

// Leaf pages are code-split so each route ships as its own chunk, loaded on
// demand. This keeps the initial bundle — and heavy deps like Recharts (pulled
// in by the benchmark/report pages) — out of first paint. The shell components
// (ProtectedRoute, DashboardLayout) stay eager since they render on every route.
const LoginPage = lazy(() => import('@/pages/LoginPage'))
const RegisterPage = lazy(() => import('@/pages/RegisterPage'))
const NotFoundPage = lazy(() => import('@/pages/NotFoundPage'))
const DashboardPage = lazy(() => import('@/pages/DashboardPage'))
const CompetitorsPage = lazy(() => import('@/pages/CompetitorsPage'))
const CompetitorDetailsPage = lazy(() => import('@/pages/CompetitorDetailsPage'))
const AccountPostsPage = lazy(() => import('@/pages/AccountPostsPage'))
const SocialAccountsPage = lazy(() => import('@/pages/SocialAccountsPage'))
const SocialAccountDetailPage = lazy(
  () => import('@/pages/SocialAccountDetailPage'),
)
const PostsPage = lazy(() => import('@/pages/PostsPage'))
const PostDetailPage = lazy(() => import('@/pages/PostDetailPage'))
const AnalysisHistoryPage = lazy(() => import('@/pages/AnalysisHistoryPage'))
const BenchmarkPage = lazy(() => import('@/pages/BenchmarkPage'))
const RecommendationsPage = lazy(() => import('@/pages/RecommendationsPage'))
const RecommendationDetailPage = lazy(
  () => import('@/pages/RecommendationDetailPage'),
)
const HooksPage = lazy(() => import('@/pages/HooksPage'))
const HookDetailPage = lazy(() => import('@/pages/HookDetailPage'))
const StrategiesPage = lazy(() => import('@/pages/StrategiesPage'))
const StrategyDetailPage = lazy(() => import('@/pages/StrategyDetailPage'))
const ReportsPage = lazy(() => import('@/pages/ReportsPage'))
const ProfilePage = lazy(() => import('@/pages/ProfilePage'))
const SettingsPage = lazy(() => import('@/pages/SettingsPage'))

function PageFallback() {
  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      <div className="h-8 w-48 animate-pulse rounded bg-muted/50" />
      <div className="mt-6 h-64 animate-pulse rounded-lg bg-muted/50" />
    </div>
  )
}

// A single Suspense boundary wrapping the whole tree so any lazy route can show
// a fallback while its chunk downloads.
function SuspenseLayout() {
  return (
    <Suspense fallback={<PageFallback />}>
      <Outlet />
    </Suspense>
  )
}

/**
 * Route table.
 *
 * /login is public. Everything else is behind <ProtectedRoute/>. The app root
 * redirects to the competitors page; the dashboard shell (sidebar) wraps the
 * /dashboard/* pages. All leaf pages are lazy-loaded under a root Suspense.
 */
export const router = createBrowserRouter([
  {
    element: <SuspenseLayout />,
    errorElement: <RouteErrorBoundary />,
    children: [
      { path: '/login', element: <LoginPage /> },
      { path: '/register', element: <RegisterPage /> },
      {
        element: <ProtectedRoute />,
        children: [
          {
            index: true,
            element: <Navigate to="/dashboard/competitors" replace />,
          },
          {
            path: 'dashboard',
            element: <DashboardLayout />,
            children: [
              { index: true, element: <DashboardPage /> },
              { path: 'competitors', element: <CompetitorsPage /> },
              {
                path: 'competitors/:competitorId',
                element: <CompetitorDetailsPage />,
              },
              {
                path: 'competitors/:competitorId/accounts/:accountId/posts',
                element: <AccountPostsPage />,
              },
              { path: 'social-accounts', element: <SocialAccountsPage /> },
              {
                path: 'social-accounts/:accountId',
                element: <SocialAccountDetailPage />,
              },
              { path: 'posts', element: <PostsPage /> },
              { path: 'posts/:postId', element: <PostDetailPage /> },
              { path: 'analysis', element: <AnalysisHistoryPage /> },
              { path: 'benchmark', element: <BenchmarkPage /> },
              {
                path: 'recommendations',
                element: <RecommendationsPage />,
              },
              {
                path: 'recommendations/:id',
                element: <RecommendationDetailPage />,
              },
              { path: 'hooks', element: <HooksPage /> },
              { path: 'hooks/:id', element: <HookDetailPage /> },
              { path: 'strategies', element: <StrategiesPage /> },
              { path: 'strategies/:id', element: <StrategyDetailPage /> },
              { path: 'reports', element: <ReportsPage /> },
              { path: 'profile', element: <ProfilePage /> },
              { path: 'settings', element: <SettingsPage /> },
            ],
          },
          { path: '*', element: <NotFoundPage /> },
        ],
      },
    ],
  },
])
