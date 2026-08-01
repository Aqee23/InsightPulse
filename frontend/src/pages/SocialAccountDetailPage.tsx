import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import {
  ArrowLeft,
  BadgeCheck,
  ExternalLink,
  Pencil,
  RefreshCw,
  Trash2,
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { PostThumbnail } from '@/features/posts/PostThumbnail'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { useCompetitor } from '@/features/competitors/hooks'
import { usePosts } from '@/features/posts/hooks'
import { DeleteSocialAccountDialog } from '@/features/social-accounts/DeleteSocialAccountDialog'
import { EditSocialAccountDialog } from '@/features/social-accounts/EditSocialAccountDialog'
import { ProfileAvatar } from '@/features/social-accounts/ProfileAvatar'
import {
  useSocialAccount,
  useSyncSocialAccount,
} from '@/features/social-accounts/hooks'
import { PLATFORM_LABELS } from '@/features/social-accounts/types'
import { getApiErrorMessage } from '@/lib/api-error'

function formatCount(n: number): string {
  return Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)
}

function formatDateTime(iso: string | null): string {
  return iso ? new Date(iso).toLocaleString() : 'Never'
}

export default function SocialAccountDetailPage() {
  const { accountId } = useParams()
  const id = Number(accountId)
  const navigate = useNavigate()

  const accountQuery = useSocialAccount(id)
  const account = accountQuery.data
  const competitorQuery = useCompetitor(account?.competitor_id ?? Number.NaN)
  const postsQuery = usePosts(id, {
    page: 1,
    page_size: 6,
    sort_by: 'published_at',
    sort_order: 'desc',
  })
  const sync = useSyncSocialAccount()

  const [editOpen, setEditOpen] = useState(false)
  const [deleteOpen, setDeleteOpen] = useState(false)
  const [syncMsg, setSyncMsg] = useState<string | null>(null)

  function handleSync() {
    if (!account) return
    sync.mutate(account.id, {
      onSuccess: (r) =>
        setSyncMsg(
          `Synced: ${r.summary.new_posts} new, ${r.summary.duplicates} duplicate${
            r.summary.duplicates === 1 ? '' : 's'
          }`,
        ),
      onError: (err) => setSyncMsg(getApiErrorMessage(err, 'Sync failed')),
    })
  }

  const backLink = (
    <Link
      to="/dashboard/social-accounts"
      className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
    >
      <ArrowLeft className="size-4" />
      Back to social accounts
    </Link>
  )

  if (accountQuery.isError) {
    return (
      <div className="mx-auto w-full max-w-6xl px-4 py-8">
        {backLink}
        <div className="mt-6 rounded-md border p-12 text-center">
          <p className="text-sm font-medium">Account not found</p>
        </div>
      </div>
    )
  }

  if (accountQuery.isLoading || !account) {
    return (
      <div className="mx-auto w-full max-w-6xl px-4 py-8">
        {backLink}
        <div className="mt-6 h-40 animate-pulse rounded-lg bg-muted/50" />
      </div>
    )
  }

  const posts = postsQuery.data?.items ?? []
  const syncing = sync.isPending && sync.variables === account.id

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      {backLink}

      <div className="mt-4 flex flex-wrap items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <ProfileAvatar
            url={account.profile_image}
            name={account.username}
            className="size-12"
          />
          <div>
            <h1 className="flex items-center gap-2 text-2xl font-bold tracking-tight">
              {PLATFORM_LABELS[account.platform]}
              {account.verified && <BadgeCheck className="size-5 text-sky-500" />}
              <Badge variant={account.is_active ? 'default' : 'secondary'}>
                {account.is_active ? 'active' : 'inactive'}
              </Badge>
            </h1>
            <a
              href={account.profile_url}
              target="_blank"
              rel="noreferrer"
              className="mt-1 inline-flex items-center gap-1 text-sm text-muted-foreground hover:underline"
            >
              @{account.username}
              <ExternalLink className="size-3" />
            </a>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button onClick={handleSync} disabled={syncing}>
            <RefreshCw className={`size-4 ${syncing ? 'animate-spin' : ''}`} />
            {syncing ? 'Syncing…' : 'Sync now'}
          </Button>
          <Button variant="outline" onClick={() => setEditOpen(true)}>
            <Pencil className="size-4" />
            Edit
          </Button>
          <Button variant="ghost" onClick={() => setDeleteOpen(true)}>
            <Trash2 className="size-4" />
            Delete
          </Button>
        </div>
      </div>

      {syncMsg && (
        <p className="mt-2 text-sm font-medium text-foreground">{syncMsg}</p>
      )}

      {/* Info */}
      <Card className="mt-6">
        <CardContent className="grid gap-4 pt-6 sm:grid-cols-2 lg:grid-cols-4">
          <Info label="Competitor">
            <Link
              to={`/dashboard/competitors/${account.competitor_id}`}
              className="text-foreground hover:underline"
            >
              {competitorQuery.data?.company_name ?? '—'}
            </Link>
          </Info>
          <Info label="Followers">{formatCount(account.followers_count)}</Info>
          <Info label="Following">{formatCount(account.following_count)}</Info>
          <Info label="Posts">{formatCount(account.posts_count)}</Info>
          <Info label="Last sync">{formatDateTime(account.last_sync)}</Info>
          <Info label="Profile URL">
            <a
              href={account.profile_url}
              target="_blank"
              rel="noreferrer"
              className="break-all text-foreground hover:underline"
            >
              {account.profile_url}
            </a>
          </Info>
        </CardContent>
      </Card>

      {/* Recent posts */}
      <div className="mt-8 flex items-center justify-between">
        <h2 className="text-lg font-semibold">Recent posts</h2>
        <Link
          to={`/dashboard/posts?social_account_id=${account.id}`}
          className="text-sm text-muted-foreground hover:text-foreground"
        >
          View all
        </Link>
      </div>

      {postsQuery.isLoading ? (
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <div key={i} className="h-40 animate-pulse rounded-lg bg-muted/50" />
          ))}
        </div>
      ) : posts.length === 0 ? (
        <p className="mt-4 text-sm text-muted-foreground">
          No posts collected yet — click “Sync now”.
        </p>
      ) : (
        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {posts.map((post) => (
            <Link
              key={post.id}
              to={`/dashboard/posts/${post.id}`}
              className="flex gap-3 rounded-lg border p-3 hover:bg-muted/40"
            >
              <PostThumbnail
                post={post}
                className="size-16 shrink-0 rounded"
              />
              <div className="min-w-0">
                <p className="line-clamp-2 text-sm">{post.caption ?? '—'}</p>
                <p className="mt-1 text-xs text-muted-foreground">
                  ♥ {formatCount(post.likes)} · 💬 {formatCount(post.comments)}
                  {post.views > 0 && <> · ▶ {formatCount(post.views)}</>}
                </p>
              </div>
            </Link>
          ))}
        </div>
      )}

      <EditSocialAccountDialog
        account={editOpen ? account : null}
        onOpenChange={(open) => setEditOpen(open)}
      />
      <DeleteSocialAccountDialog
        account={deleteOpen ? account : null}
        onOpenChange={(open) => setDeleteOpen(open)}
        onDeleted={() => navigate('/dashboard/social-accounts')}
      />
    </div>
  )
}

function Info({
  label,
  children,
}: {
  label: string
  children: React.ReactNode
}) {
  return (
    <div>
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="mt-0.5 text-sm font-medium">{children}</p>
    </div>
  )
}
