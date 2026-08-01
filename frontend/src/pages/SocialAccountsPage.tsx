import { useState } from 'react'
import { Link } from 'react-router'
import { BadgeCheck, Plus, RefreshCw } from 'lucide-react'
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
import { AddSocialAccountDialog } from '@/features/social-accounts/AddSocialAccountDialog'
import { DeleteSocialAccountDialog } from '@/features/social-accounts/DeleteSocialAccountDialog'
import { EditSocialAccountDialog } from '@/features/social-accounts/EditSocialAccountDialog'
import { ProfileAvatar } from '@/features/social-accounts/ProfileAvatar'
import {
  useAllSocialAccounts,
  useSyncSocialAccount,
} from '@/features/social-accounts/hooks'
import { PLATFORM_LABELS } from '@/features/social-accounts/types'
import type { SocialAccount } from '@/features/social-accounts/types'

function formatCount(n: number): string {
  return Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)
}

function formatDateTime(iso: string | null): string {
  return iso ? new Date(iso).toLocaleString() : 'Never'
}

export default function SocialAccountsPage() {
  const { data, isLoading, isError, refetch } = useAllSocialAccounts()
  const sync = useSyncSocialAccount()
  const [addOpen, setAddOpen] = useState(false)
  const [editing, setEditing] = useState<SocialAccount | null>(null)
  const [deleting, setDeleting] = useState<SocialAccount | null>(null)

  const accounts = data ?? []

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Social Accounts</h1>
          <p className="text-sm text-muted-foreground">
            Every social account connected across your competitors.
          </p>
        </div>
        <Button onClick={() => setAddOpen(true)}>
          <Plus className="size-4" />
          Add account
        </Button>
      </div>

      <div className="mt-6 overflow-x-auto rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Platform</TableHead>
              <TableHead>Username</TableHead>
              <TableHead className="text-right">Followers</TableHead>
              <TableHead className="text-right">Posts</TableHead>
              <TableHead>Last Sync</TableHead>
              <TableHead>Status</TableHead>
              <TableHead className="text-right">Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isError ? (
              <TableRow>
                <TableCell colSpan={7} className="py-10 text-center">
                  <p className="text-sm font-medium">
                    Couldn&apos;t load accounts.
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
                  <TableCell colSpan={7}>
                    <div className="h-6 w-full animate-pulse rounded bg-muted/50" />
                  </TableCell>
                </TableRow>
              ))
            ) : accounts.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} className="py-12 text-center">
                  <p className="text-sm font-medium">No accounts connected</p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Connect a competitor&apos;s social account to start.
                  </p>
                  <Button
                    className="mt-3"
                    size="sm"
                    onClick={() => setAddOpen(true)}
                  >
                    Add account
                  </Button>
                </TableCell>
              </TableRow>
            ) : (
              accounts.map((account) => {
                const syncing =
                  sync.isPending && sync.variables === account.id
                return (
                  <TableRow key={account.id}>
                    <TableCell className="font-medium">
                      <span className="inline-flex items-center gap-1">
                        {PLATFORM_LABELS[account.platform]}
                        {account.verified && (
                          <BadgeCheck className="size-4 text-sky-500" />
                        )}
                      </span>
                    </TableCell>
                    <TableCell>
                      <div className="flex items-center gap-3">
                        <ProfileAvatar
                          url={account.profile_image}
                          name={account.username}
                          className="size-9"
                        />
                        <div>
                          <div>@{account.username}</div>
                          {account.competitor_name && (
                            <div className="text-xs text-muted-foreground">
                              {account.competitor_name}
                            </div>
                          )}
                        </div>
                      </div>
                    </TableCell>
                    <TableCell className="text-right">
                      {formatCount(account.followers_count)}
                    </TableCell>
                    <TableCell className="text-right">
                      {formatCount(account.posts_count)}
                    </TableCell>
                    <TableCell className="text-sm text-muted-foreground">
                      {formatDateTime(account.last_sync)}
                    </TableCell>
                    <TableCell>
                      <Badge
                        variant={account.is_active ? 'default' : 'secondary'}
                      >
                        {account.is_active ? 'active' : 'inactive'}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="flex justify-end gap-1">
                        <Button
                          variant="ghost"
                          size="sm"
                          disabled={syncing}
                          onClick={() => sync.mutate(account.id)}
                        >
                          <RefreshCw
                            className={`size-4 ${syncing ? 'animate-spin' : ''}`}
                          />
                          {syncing ? 'Syncing…' : 'Sync'}
                        </Button>
                        <Link
                          to={`/dashboard/social-accounts/${account.id}`}
                          className={buttonVariants({
                            variant: 'ghost',
                            size: 'sm',
                          })}
                        >
                          View
                        </Link>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => setEditing(account)}
                        >
                          Edit
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => setDeleting(account)}
                        >
                          Delete
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                )
              })
            )}
          </TableBody>
        </Table>
      </div>

      {data && data.length > 0 && (
        <p className="mt-4 text-sm text-muted-foreground">
          {data.length} account{data.length === 1 ? '' : 's'}
        </p>
      )}

      <AddSocialAccountDialog open={addOpen} onOpenChange={setAddOpen} />
      <EditSocialAccountDialog
        account={editing}
        onOpenChange={(open) => {
          if (!open) setEditing(null)
        }}
      />
      <DeleteSocialAccountDialog
        account={deleting}
        onOpenChange={(open) => {
          if (!open) setDeleting(null)
        }}
      />
    </div>
  )
}
