import { useState } from 'react'
import { Link } from 'react-router'
import { Plus } from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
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
import { CompetitorFormDialog } from '@/features/competitors/CompetitorFormDialog'
import { DeleteCompetitorDialog } from '@/features/competitors/DeleteCompetitorDialog'
import {
  useCompetitors,
  useIndustries,
  useSetCompetitorStatus,
} from '@/features/competitors/hooks'
import type { Competitor } from '@/features/competitors/types'
import { useDebounce } from '@/hooks/use-debounce'

const PAGE_SIZE = 10
const ALL = 'all'

export default function CompetitorsPage() {
  const [searchInput, setSearchInput] = useState('')
  const search = useDebounce(searchInput, 300)
  const [industry, setIndustry] = useState(ALL)
  const [statusFilter, setStatusFilter] = useState(ALL)
  const [page, setPage] = useState(1)

  const [formOpen, setFormOpen] = useState(false)
  const [editing, setEditing] = useState<Competitor | null>(null)
  const [deleting, setDeleting] = useState<Competitor | null>(null)

  const params = {
    page,
    page_size: PAGE_SIZE,
    ...(search.trim() ? { search: search.trim() } : {}),
    ...(industry !== ALL ? { industry } : {}),
    ...(statusFilter !== ALL
      ? { status: statusFilter as 'active' | 'inactive' }
      : {}),
  }

  const { data, isLoading, isError, refetch } = useCompetitors(params)
  const industriesQuery = useIndustries()
  const setStatus = useSetCompetitorStatus()

  const totalPages = Math.max(1, data?.pages ?? 1)

  function openCreate() {
    setEditing(null)
    setFormOpen(true)
  }

  function openEdit(competitor: Competitor) {
    setEditing(competitor)
    setFormOpen(true)
  }

  function toggleStatus(competitor: Competitor) {
    setStatus.mutate({
      id: competitor.id,
      status: competitor.is_active ? 'inactive' : 'active',
    })
  }

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Competitors</h1>
          <p className="text-sm text-muted-foreground">
            Manage the competitors you track.
          </p>
        </div>
        <Button onClick={openCreate}>
          <Plus className="size-4" />
          Add competitor
        </Button>
      </div>

      {/* Filters */}
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <Input
          placeholder="Search company or industry…"
          value={searchInput}
          onChange={(e) => {
            setSearchInput(e.target.value)
            setPage(1)
          }}
          className="max-w-xs"
        />
        <Select
          value={industry}
          onValueChange={(v) => {
            setIndustry(v ?? ALL)
            setPage(1)
          }}
        >
          <SelectTrigger className="w-44">
            <SelectValue placeholder="Industry" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All industries</SelectItem>
            {(industriesQuery.data ?? []).map((ind) => (
              <SelectItem key={ind} value={ind}>
                {ind}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select
          value={statusFilter}
          onValueChange={(v) => {
            setStatusFilter(v ?? ALL)
            setPage(1)
          }}
        >
          <SelectTrigger className="w-40">
            <SelectValue placeholder="Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All statuses</SelectItem>
            <SelectItem value="active">Active</SelectItem>
            <SelectItem value="inactive">Inactive</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Table */}
      <div className="mt-4 overflow-x-auto rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Company</TableHead>
              <TableHead>Website</TableHead>
              <TableHead>Industry</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isError ? (
              <TableRow>
                <TableCell colSpan={5} className="py-10 text-center">
                  <p className="text-sm font-medium">
                    Couldn&apos;t load competitors.
                  </p>
                  <Button
                    variant="outline"
                    size="sm"
                    className="mt-3"
                    onClick={() => void refetch()}
                  >
                    Retry
                  </Button>
                </TableCell>
              </TableRow>
            ) : isLoading ? (
              [0, 1, 2].map((i) => (
                <TableRow key={i}>
                  <TableCell colSpan={5}>
                    <div className="h-6 w-full animate-pulse rounded bg-muted/50" />
                  </TableCell>
                </TableRow>
              ))
            ) : !data || data.items.length === 0 ? (
              <TableRow>
                <TableCell colSpan={5} className="py-12 text-center">
                  <p className="text-sm font-medium">No competitors found</p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Try adjusting your filters, or add one.
                  </p>
                  <Button className="mt-3" size="sm" onClick={openCreate}>
                    Add competitor
                  </Button>
                </TableCell>
              </TableRow>
            ) : (
              data.items.map((competitor) => (
                <TableRow key={competitor.id}>
                  <TableCell className="font-medium">
                    <Link
                      to={`/dashboard/competitors/${competitor.id}`}
                      className="hover:underline"
                    >
                      {competitor.company_name}
                    </Link>
                  </TableCell>
                  <TableCell className="max-w-[220px] truncate">
                    <a
                      href={competitor.website}
                      target="_blank"
                      rel="noreferrer"
                      className="hover:underline"
                    >
                      {competitor.website}
                    </a>
                  </TableCell>
                  <TableCell>{competitor.industry ?? '—'}</TableCell>
                  <TableCell>
                    <Badge
                      variant={competitor.is_active ? 'default' : 'secondary'}
                    >
                      {competitor.status}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-right">
                    <div className="flex justify-end gap-1">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => openEdit(competitor)}
                      >
                        Edit
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        disabled={setStatus.isPending}
                        onClick={() => toggleStatus(competitor)}
                      >
                        {competitor.is_active ? 'Deactivate' : 'Activate'}
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setDeleting(competitor)}
                      >
                        Delete
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))
            )}
          </TableBody>
        </Table>
      </div>

      {/* Pagination */}
      {data && data.total > 0 && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-muted-foreground">
            {data.total} competitor{data.total === 1 ? '' : 's'}
          </p>
          <div className="flex items-center gap-2">
            <Button
              variant="outline"
              size="sm"
              disabled={page <= 1}
              onClick={() => setPage((p) => p - 1)}
            >
              Previous
            </Button>
            <span className="text-sm">
              Page {data.page} of {totalPages}
            </span>
            <Button
              variant="outline"
              size="sm"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => p + 1)}
            >
              Next
            </Button>
          </div>
        </div>
      )}

      <CompetitorFormDialog
        open={formOpen}
        onOpenChange={setFormOpen}
        competitor={editing}
      />
      <DeleteCompetitorDialog
        competitor={deleting}
        onOpenChange={(open) => {
          if (!open) setDeleting(null)
        }}
      />
    </div>
  )
}
