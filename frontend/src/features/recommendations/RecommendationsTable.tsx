import { useState } from 'react'
import { Link } from 'react-router'
import { Eye, Trash2 } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button, buttonVariants } from '@/components/ui/button'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { DeleteRecommendationDialog } from './DeleteRecommendationDialog'
import { useUpdateRecommendationStatus } from './hooks'
import { CATEGORY_LABELS, STATUS_LABELS, STATUSES } from './types'
import type {
  Priority,
  Recommendation,
  RecommendationStatus,
} from './types'

const PRIORITY_VARIANT: Record<
  Priority,
  'default' | 'secondary' | 'destructive'
> = {
  high: 'destructive',
  medium: 'default',
  low: 'secondary',
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString()
}

export function RecommendationsTable({ items }: { items: Recommendation[] }) {
  const [deleteTarget, setDeleteTarget] = useState<Recommendation | null>(null)
  const statusMutation = useUpdateRecommendationStatus()

  return (
    <>
      <div className="mt-6 rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Priority</TableHead>
              <TableHead>Category</TableHead>
              <TableHead>Recommendation</TableHead>
              <TableHead>Confidence</TableHead>
              <TableHead>Status</TableHead>
              <TableHead>Created</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {items.map((r) => (
              <TableRow key={r.id}>
                <TableCell>
                  <Badge
                    variant={PRIORITY_VARIANT[r.priority]}
                    className="capitalize"
                  >
                    {r.priority}
                  </Badge>
                </TableCell>
                <TableCell className="whitespace-nowrap text-sm">
                  {CATEGORY_LABELS[r.category]}
                </TableCell>
                <TableCell className="max-w-xs">
                  <Link
                    to={`/dashboard/recommendations/${r.id}`}
                    className="font-medium hover:underline"
                  >
                    {r.title}
                  </Link>
                  <p className="truncate text-xs text-muted-foreground">
                    {r.competitor_name}
                  </p>
                </TableCell>
                <TableCell>{Math.round(r.confidence_score * 100)}%</TableCell>
                <TableCell>
                  <Select
                    value={r.status}
                    onValueChange={(v) =>
                      statusMutation.mutate({
                        id: r.id,
                        status: (v ?? r.status) as RecommendationStatus,
                      })
                    }
                  >
                    <SelectTrigger className="h-8 w-36">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {STATUSES.map((s) => (
                        <SelectItem key={s} value={s}>
                          {STATUS_LABELS[s]}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </TableCell>
                <TableCell className="whitespace-nowrap text-sm text-muted-foreground">
                  {formatDate(r.created_at)}
                </TableCell>
                <TableCell>
                  <div className="flex items-center justify-end gap-1">
                    <Link
                      to={`/dashboard/recommendations/${r.id}`}
                      aria-label="View recommendation"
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
                      aria-label="Delete recommendation"
                      onClick={() => setDeleteTarget(r)}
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

      <DeleteRecommendationDialog
        recommendation={deleteTarget}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null)
        }}
      />
    </>
  )
}
