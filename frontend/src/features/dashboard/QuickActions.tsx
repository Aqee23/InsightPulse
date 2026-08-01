import { Link } from 'react-router'
import {
  Building2,
  Lightbulb,
  RefreshCw,
  Share2,
  Sparkles,
} from 'lucide-react'
import type { LucideIcon } from 'lucide-react'
import { Card, CardContent } from '@/components/ui/card'

interface QuickAction {
  label: string
  description: string
  to: string
  icon: LucideIcon
}

// Every destination is an existing route (see router/index.tsx).
const ACTIONS: QuickAction[] = [
  {
    label: 'Add Competitor',
    description: 'Track a new competitor',
    to: '/dashboard/competitors',
    icon: Building2,
  },
  {
    label: 'Connect Account',
    description: 'Link a social profile',
    to: '/dashboard/social-accounts',
    icon: Share2,
  },
  {
    label: 'Sync Posts',
    description: 'Pull the latest posts',
    to: '/dashboard/posts',
    icon: RefreshCw,
  },
  {
    label: 'Run AI Analysis',
    description: 'Analyze collected posts',
    to: '/dashboard/analysis',
    icon: Sparkles,
  },
  {
    label: 'Generate Recommendations',
    description: 'Get strategy suggestions',
    to: '/dashboard/recommendations',
    icon: Lightbulb,
  },
]

export function QuickActions() {
  return (
    <div>
      <p className="mb-3 text-sm font-medium">Quick actions</p>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
        {ACTIONS.map((a) => (
          <Link key={a.label} to={a.to} className="group">
            <Card className="h-full transition-colors hover:border-primary/40 hover:bg-muted/40">
              <CardContent className="flex flex-col gap-2 pt-6">
                <span className="flex size-9 items-center justify-center rounded-md bg-primary/10 text-primary">
                  <a.icon className="size-4" />
                </span>
                <p className="text-sm font-medium">{a.label}</p>
                <p className="text-xs text-muted-foreground">{a.description}</p>
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  )
}
