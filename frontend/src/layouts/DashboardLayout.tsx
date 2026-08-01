import { useState } from 'react'
import { NavLink, Outlet } from 'react-router'
import {
  BarChart3,
  Building2,
  ClipboardList,
  Compass,
  Image as ImageIcon,
  LayoutDashboard,
  Lightbulb,
  LogOut,
  Megaphone,
  Menu,
  Settings as SettingsIcon,
  Share2,
  Sparkles,
  User as UserIcon,
} from 'lucide-react'
import { Button } from '@/components/ui/button'
import { APP_NAME } from '@/config/constants'
import { useAuth } from '@/features/auth/use-auth'
import { cn } from '@/lib/utils'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard, end: true },
  { to: '/dashboard/competitors', label: 'Competitors', icon: Building2 },
  { to: '/dashboard/social-accounts', label: 'Social Accounts', icon: Share2 },
  { to: '/dashboard/posts', label: 'Posts', icon: ImageIcon },
  { to: '/dashboard/analysis', label: 'Analysis', icon: Sparkles },
  { to: '/dashboard/benchmark', label: 'Benchmark', icon: BarChart3 },
  {
    to: '/dashboard/recommendations',
    label: 'Recommendations',
    icon: Lightbulb,
  },
  { to: '/dashboard/hooks', label: 'AI Hook Generator', icon: Megaphone },
  {
    to: '/dashboard/strategies',
    label: 'Stop / Start / Continue',
    icon: Compass,
  },
  {
    to: '/dashboard/reports',
    label: 'Dashboard Reports',
    icon: ClipboardList,
  },
  { to: '/dashboard/profile', label: 'Profile', icon: UserIcon },
  { to: '/dashboard/settings', label: 'Settings', icon: SettingsIcon },
]

export default function DashboardLayout() {
  const { user, logout } = useAuth()
  const [mobileOpen, setMobileOpen] = useState(false)

  const sidebar = (
    <div className="flex h-full flex-col">
      <div className="flex h-14 items-center border-b px-4">
        <span className="text-sm font-semibold tracking-tight">{APP_NAME}</span>
      </div>
      <nav className="flex-1 space-y-1 p-3">
        {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
          <NavLink
            key={to}
            to={to}
            end={end}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              cn(
                'flex items-center gap-3 rounded-md px-3 py-2 text-sm',
                isActive
                  ? 'bg-muted font-medium text-foreground'
                  : 'text-muted-foreground hover:bg-muted hover:text-foreground',
              )
            }
          >
            <Icon className="size-4" />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="border-t p-3">
        <Button
          variant="ghost"
          className="w-full justify-start gap-3"
          onClick={logout}
        >
          <LogOut className="size-4" />
          Logout
        </Button>
      </div>
    </div>
  )

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      {/* Desktop sidebar */}
      <aside className="hidden w-60 shrink-0 border-r md:block">
        {sidebar}
      </aside>

      {/* Mobile drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 md:hidden">
          <button
            aria-label="Close menu"
            className="absolute inset-0 bg-black/40"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="absolute top-0 left-0 h-full w-60 border-r bg-background">
            {sidebar}
          </aside>
        </div>
      )}

      {/* Main column */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b px-4">
          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            aria-label="Open menu"
            onClick={() => setMobileOpen(true)}
          >
            <Menu className="size-5" />
          </Button>
          <span className="ml-auto text-sm text-muted-foreground">
            {user?.email}
          </span>
        </header>
        <main className="flex-1">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
