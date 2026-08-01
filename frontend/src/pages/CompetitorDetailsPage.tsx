import { useState } from 'react'
import { Link, useParams } from 'react-router'
import {
  ArrowLeft,
  BadgeCheck,
  ExternalLink,
  Images,
  Pencil,
  Plus,
  RefreshCw,
  Trash2,
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Button, buttonVariants } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardFooter,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import { useCompetitor } from '@/features/competitors/hooks'
import { AddSocialAccountDialog } from '@/features/social-accounts/AddSocialAccountDialog'
import { DeleteSocialAccountDialog } from '@/features/social-accounts/DeleteSocialAccountDialog'
import { EditSocialAccountDialog } from '@/features/social-accounts/EditSocialAccountDialog'
import {
  useSocialAccounts,
  useSyncSocialAccount,
} from '@/features/social-accounts/hooks'
import { PLATFORM_LABELS } from '@/features/social-accounts/types'
import type { SocialAccount } from '@/features/social-accounts/types'
import { getApiErrorMessage } from '@/lib/api-error'

function formatCount(n: number): string {
  return Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)
}

function formatDateTime(iso: string | null): string {
  if (!iso) return 'Never'
  return new Date(iso).toLocaleString()
}

export default function CompetitorDetailsPage() {
  const { competitorId } = useParams()
  const id = Number(competitorId)

  const competitorQuery = useCompetitor(id)
  const accountsQuery = useSocialAccounts(id)
  const sync = useSyncSocialAccount()

  const [addOpen, setAddOpen] = useState(false)
  const [editing, setEditing] = useState<SocialAccount | null>(null)
  const [deleting, setDeleting] = useState<SocialAccount | null>(null)
  const [syncMsg, setSyncMsg] = useState<Record<number, string>>({})

  function handleSync(accountId: number) {
    sync.mutate(accountId, {
      onSuccess: (result) =>
        setSyncMsg((prev) => ({
          ...prev,
          [accountId]: `Synced: ${result.summary.new_posts} new, ${result.summary.duplicates} duplicate${
            result.summary.duplicates === 1 ? '' : 's'
          }`,
        })),
      onError: (err) =>
        setSyncMsg((prev) => ({
          ...prev,
          [accountId]: getApiErrorMessage(err, 'Sync failed'),
        })),
    })
  }

  const competitor = competitorQuery.data
  const accounts = accountsQuery.data ?? []

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      <Link
        to="/dashboard/competitors"
        className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" />
        Back to competitors
      </Link>

      {/* Competitor header */}
      <div className="mt-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            {competitorQuery.isLoading
              ? 'Loading…'
              : (competitor?.company_name ?? 'Competitor')}
          </h1>
          {competitor && (
            <>
              <p className="mt-1 flex flex-wrap items-center gap-2 text-sm text-muted-foreground">
                <a
                  href={competitor.website}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 hover:underline"
                >
                  {competitor.website}
                  <ExternalLink className="size-3" />
                </a>
                {competitor.industry && <span>· {competitor.industry}</span>}
                <Badge variant={competitor.is_active ? 'default' : 'secondary'}>
                  {competitor.status}
                </Badge>
              </p>
              {competitor.description && (
                <p className="mt-2 max-w-2xl text-sm text-muted-foreground">
                  {competitor.description}
                </p>
              )}
            </>
          )}
        </div>
        <Button onClick={() => setAddOpen(true)} disabled={!competitor}>
          <Plus className="size-4" />
          Add account
        </Button>
      </div>

      <h2 className="mt-8 text-lg font-semibold">Connected accounts</h2>

      {/* Accounts */}
      {accountsQuery.isError ? (
        <div className="mt-4 rounded-md border p-8 text-center">
          <p className="text-sm font-medium">Couldn&apos;t load accounts.</p>
          <Button
            variant="outline"
            size="sm"
            className="mt-3"
            onClick={() => void accountsQuery.refetch()}
          >
            Retry
          </Button>
        </div>
      ) : accountsQuery.isLoading ? (
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <div
              key={i}
              className="h-48 animate-pulse rounded-lg bg-muted/50"
            />
          ))}
        </div>
      ) : accounts.length === 0 ? (
        <div className="mt-4 rounded-md border p-12 text-center">
          <p className="text-sm font-medium">No accounts connected yet</p>
          <p className="mt-1 text-sm text-muted-foreground">
            Connect a social account to start collecting posts.
          </p>
          <Button
            className="mt-3"
            size="sm"
            onClick={() => setAddOpen(true)}
            disabled={!competitor}
          >
            Add account
          </Button>
        </div>
      ) : (
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {accounts.map((account) => {
            const syncing = sync.isPending && sync.variables === account.id
            return (
              <Card key={account.id} className="flex flex-col">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    {PLATFORM_LABELS[account.platform]}
                    {account.verified && (
                      <BadgeCheck className="size-4 text-sky-500" />
                    )}
                    {!account.is_active && (
                      <Badge variant="secondary">inactive</Badge>
                    )}
                  </CardTitle>
                  <a
                    href={account.profile_url}
                    target="_blank"
                    rel="noreferrer"
                    className="inline-flex w-fit items-center gap-1 text-sm text-muted-foreground hover:underline"
                  >
                    @{account.username}
                    <ExternalLink className="size-3" />
                  </a>
                </CardHeader>
                <CardContent className="flex-1">
                  <div className="grid grid-cols-3 gap-2 text-center">
                    <Metric label="Followers" value={account.followers_count} />
                    <Metric label="Following" value={account.following_count} />
                    <Metric label="Posts" value={account.posts_count} />
                  </div>
                  <p className="mt-3 text-xs text-muted-foreground">
                    Last sync: {formatDateTime(account.last_sync)}
                  </p>
                  {syncMsg[account.id] && (
                    <p className="mt-1 text-xs font-medium text-foreground">
                      {syncMsg[account.id]}
                    </p>
                  )}
                </CardContent>
                <CardFooter className="flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    onClick={() => handleSync(account.id)}
                    disabled={syncing}
                  >
                    <RefreshCw
                      className={`size-4 ${syncing ? 'animate-spin' : ''}`}
                    />
                    {syncing ? 'Syncing…' : 'Sync now'}
                  </Button>
                  <Link
                    to={`/dashboard/competitors/${id}/accounts/${account.id}/posts`}
                    className={buttonVariants({ variant: 'outline', size: 'sm' })}
                  >
                    <Images className="size-4" />
                    View posts
                  </Link>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => setEditing(account)}
                  >
                    <Pencil className="size-4" />
                  </Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => setDeleting(account)}
                  >
                    <Trash2 className="size-4" />
                  </Button>
                </CardFooter>
              </Card>
            )
          })}
        </div>
      )}

      <AddSocialAccountDialog
        open={addOpen}
        onOpenChange={setAddOpen}
        competitorId={id}
      />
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

function Metric({ label, value }: { label: string; value: number }) {
  return (
    <div>
      <p className="text-base font-semibold">{formatCount(value)}</p>
      <p className="text-xs text-muted-foreground">{label}</p>
    </div>
  )
}
