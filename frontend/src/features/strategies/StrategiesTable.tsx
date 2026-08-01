import { useState } from 'react'
import { Link } from 'react-router'
import { Check, Eye, EyeOff, Rocket, Trash2 } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button, buttonVariants } from '@/components/ui/button'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { DeleteStrategyDialog } from './DeleteStrategyDialog'
import { useUpdateStrategyStatus } from './hooks'
import {
  CATEGORY_LABELS,
  STRATEGY_STATUS_LABELS,
  STRATEGY_TYPE_LABELS,
} from './types'
import type { Strategy, StrategyStatus, StrategyType } from './types'

const TYPE_VARIANT: Record<
  StrategyType,
  'default' | 'secondary' | 'destructive'
> = {
  stop: 'destructive',
  start: 'default',
  continue: 'secondary',
}

const STATUS_VARIANT: Record<
  StrategyStatus,
  'default' | 'secondary' | 'destructive' | 'outline'
> = {
  new: 'secondary',
  approved: 'default',
  implemented: 'outline',
  ignored: 'destructive',
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString()
}

export function StrategiesTable({ items }: { items: Strategy[] }) {
  const [deleteTarget, setDeleteTarget] = useState<Strategy | null>(null)
  const statusMutation = useUpdateStrategyStatus()

  const setStatus = (id: number, status: StrategyStatus) =>
    statusMutation.mutate({ id, status })

  return (
    <>
      <div className="mt-6 rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Strategy</TableHead>
              <TableHead>Type</TableHead>
              <TableHead>Category</TableHead>
              <TableHead>Confidence</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Created</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {items.map((s) => (
              <TableRow key={s.id}>
                <TableCell className="max-w-sm">
                  <Link
                    to={`/dashboard/strategies/${s.id}`}
                    className="line-clamp-2 font-medium hover:underline"
                  >
                    {s.title}
                  </Link>
                  <p className="truncate text-xs text-muted-foreground">
                    {s.competitor_name}
                  </p>
                </TableCell>
                <TableCell>
                  <Badge variant={TYPE_VARIANT[s.strategy_type]}>
                    {STRATEGY_TYPE_LABELS[s.strategy_type]}
                  </Badge>
                </TableCell>
                <TableCell className="whitespace-nowrap text-sm">
                  {CATEGORY_LABELS[s.category]}
                </TableCell>
                <TableCell>{Math.round(s.confidence_score * 100)}%</TableCell>
                <TableCell>
                  <Badge variant={STATUS_VARIANT[s.status]}>
                    {STRATEGY_STATUS_LABELS[s.status]}
                  </Badge>
                </TableCell>
                <TableCell className="whitespace-nowrap text-sm text-muted-foreground">
                  {formatDate(s.created_at)}
                </TableCell>
                <TableCell>
                  <div className="flex items-center justify-end gap-1">
                    <Link
                      to={`/dashboard/strategies/${s.id}`}
                      aria-label="View strategy"
                      className={buttonVariants({
                        variant: 'ghost',
                        size: 'icon',
                      })}
                    >
                      <Eye className="size-4" />
                    </Link>
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label="Approve strategy"
                      onClick={() => setStatus(s.id, 'approved')}
                    >
                      <Check className="size-4 text-green-600" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label="Mark implemented"
                      onClick={() => setStatus(s.id, 'implemented')}
                    >
                      <Rocket className="size-4 text-primary" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label="Ignore strategy"
                      onClick={() => setStatus(s.id, 'ignored')}
                    >
                      <EyeOff className="size-4 text-muted-foreground" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label="Delete strategy"
                      onClick={() => setDeleteTarget(s)}
                    >
                      <Trash2 className="size-4 text-destructive" />
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </div>

      <DeleteStrategyDialog
        strategy={deleteTarget}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null)
        }}
      />
    </>
  )
}
