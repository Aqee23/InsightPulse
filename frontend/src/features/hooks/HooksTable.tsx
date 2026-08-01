import { useState } from 'react'
import { Link } from 'react-router'
import { Check, Copy, Eye, Trash2, X } from 'lucide-react'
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
import { DeleteHookDialog } from './DeleteHookDialog'
import { useUpdateHookStatus } from './hooks'
import {
  HOOK_STATUS_LABELS,
  HOOK_TYPE_LABELS,
  TONE_LABELS,
} from './types'
import type { Hook, HookStatus } from './types'

const STATUS_VARIANT: Record<
  HookStatus,
  'default' | 'secondary' | 'destructive' | 'outline'
> = {
  new: 'secondary',
  approved: 'default',
  rejected: 'destructive',
  copied: 'outline',
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString()
}

export function HooksTable({ items }: { items: Hook[] }) {
  const [deleteTarget, setDeleteTarget] = useState<Hook | null>(null)
  const statusMutation = useUpdateHookStatus()

  const setStatus = (id: number, status: HookStatus) =>
    statusMutation.mutate({ id, status })

  const copy = (h: Hook) => {
    void navigator.clipboard?.writeText(h.hook)
    setStatus(h.id, 'copied') // copying marks the hook as used
  }

  return (
    <>
      <div className="mt-6 rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Hook</TableHead>
              <TableHead>Type</TableHead>
              <TableHead>Tone</TableHead>
              <TableHead>Confidence</TableHead>
              <TableHead>Source Competitor</TableHead>
              <TableHead>Created</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {items.map((h) => (
              <TableRow key={h.id}>
                <TableCell className="max-w-sm">
                  <Link
                    to={`/dashboard/hooks/${h.id}`}
                    className="line-clamp-2 font-medium hover:underline"
                  >
                    {h.hook}
                  </Link>
                  <Badge
                    variant={STATUS_VARIANT[h.status]}
                    className="mt-1"
                  >
                    {HOOK_STATUS_LABELS[h.status]}
                  </Badge>
                </TableCell>
                <TableCell className="whitespace-nowrap text-sm">
                  {HOOK_TYPE_LABELS[h.hook_type]}
                </TableCell>
                <TableCell className="whitespace-nowrap text-sm">
                  {TONE_LABELS[h.tone]}
                </TableCell>
                <TableCell>{Math.round(h.confidence_score * 100)}%</TableCell>
                <TableCell className="whitespace-nowrap text-sm">
                  {h.competitor_name}
                </TableCell>
                <TableCell className="whitespace-nowrap text-sm text-muted-foreground">
                  {formatDate(h.created_at)}
                </TableCell>
                <TableCell>
                  <div className="flex items-center justify-end gap-1">
                    <Link
                      to={`/dashboard/hooks/${h.id}`}
                      aria-label="View hook"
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
                      aria-label="Copy hook"
                      onClick={() => copy(h)}
                    >
                      <Copy className="size-4" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label="Approve hook"
                      onClick={() => setStatus(h.id, 'approved')}
                    >
                      <Check className="size-4 text-green-600" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label="Reject hook"
                      onClick={() => setStatus(h.id, 'rejected')}
                    >
                      <X className="size-4 text-destructive" />
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      aria-label="Delete hook"
                      onClick={() => setDeleteTarget(h)}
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

      <DeleteHookDialog
        hook={deleteTarget}
        onOpenChange={(open) => {
          if (!open) setDeleteTarget(null)
        }}
      />
    </>
  )
}
