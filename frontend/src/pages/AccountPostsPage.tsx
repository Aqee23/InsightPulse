import { useState } from 'react'
import { Link, useParams } from 'react-router'
import {
  ArrowLeft,
  BadgeCheck,
  Eye,
  Heart,
  MessageCircle,
  Share2,
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { PostThumbnail } from '@/features/posts/PostThumbnail'
import { Button } from '@/components/ui/button'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { usePosts } from '@/features/posts/hooks'
import { MEDIA_TYPES } from '@/features/posts/types'
import type { MediaType, Post, PostSortBy } from '@/features/posts/types'
import { useSocialAccount } from '@/features/social-accounts/hooks'
import { PLATFORM_LABELS } from '@/features/social-accounts/types'

const PAGE_SIZE = 12
const ALL = 'all'

const SORT_LABELS: Record<PostSortBy, string> = {
  published_at: 'Newest',
  likes: 'Most liked',
  comments: 'Most comments',
  shares: 'Most shared',
  views: 'Most viewed',
  scraped_at: 'Recently collected',
}
const SORT_OPTIONS: PostSortBy[] = [
  'published_at',
  'likes',
  'comments',
  'shares',
  'views',
]

function formatCount(n: number): string {
  return Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)
}

function formatDate(iso: string | null): string {
  if (!iso) return '—'
  return new Date(iso).toLocaleDateString()
}

export default function AccountPostsPage() {
  const { competitorId, accountId } = useParams()
  const id = Number(accountId)

  const accountQuery = useSocialAccount(id)
  const [page, setPage] = useState(1)
  const [mediaType, setMediaType] = useState<MediaType | typeof ALL>(ALL)
  const [sortBy, setSortBy] = useState<PostSortBy>('published_at')

  const params = {
    page,
    page_size: PAGE_SIZE,
    sort_by: sortBy,
    sort_order: 'desc' as const,
    ...(mediaType !== ALL ? { media_type: mediaType } : {}),
  }
  const { data, isLoading, isError, refetch } = usePosts(id, params)

  const account = accountQuery.data
  const totalPages = Math.max(1, data?.pages ?? 1)
  const posts = data?.items ?? []

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      <Link
        to={`/dashboard/competitors/${competitorId}`}
        className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" />
        Back to accounts
      </Link>

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <h1 className="text-2xl font-bold tracking-tight">
          {account ? PLATFORM_LABELS[account.platform] : 'Posts'}
        </h1>
        {account && (
          <span className="inline-flex items-center gap-1 text-muted-foreground">
            @{account.username}
            {account.verified && (
              <BadgeCheck className="size-4 text-sky-500" />
            )}
          </span>
        )}
      </div>
      <p className="mt-1 text-sm text-muted-foreground">Collected posts.</p>

      {/* Filters */}
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <Select
          value={mediaType}
          onValueChange={(v) => {
            setMediaType((v as MediaType | typeof ALL) ?? ALL)
            setPage(1)
          }}
        >
          <SelectTrigger className="w-40">
            <SelectValue placeholder="Media type" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All media</SelectItem>
            {MEDIA_TYPES.map((m) => (
              <SelectItem key={m} value={m}>
                {m[0].toUpperCase() + m.slice(1)}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
        <Select
          value={sortBy}
          onValueChange={(v) => {
            setSortBy((v as PostSortBy) ?? 'published_at')
            setPage(1)
          }}
        >
          <SelectTrigger className="w-48">
            <SelectValue placeholder="Sort by" />
          </SelectTrigger>
          <SelectContent>
            {SORT_OPTIONS.map((s) => (
              <SelectItem key={s} value={s}>
                {SORT_LABELS[s]}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Grid */}
      {isError ? (
        <div className="mt-6 rounded-md border p-10 text-center">
          <p className="text-sm font-medium">Couldn&apos;t load posts.</p>
          <Button
            variant="outline"
            size="sm"
            className="mt-3"
            onClick={() => void refetch()}
          >
            Retry
          </Button>
        </div>
      ) : isLoading ? (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, i) => (
            <div key={i} className="h-72 animate-pulse rounded-lg bg-muted/50" />
          ))}
        </div>
      ) : posts.length === 0 ? (
        <div className="mt-6 rounded-md border p-12 text-center">
          <p className="text-sm font-medium">No posts yet</p>
          <p className="mt-1 text-sm text-muted-foreground">
            Run a sync from the account page to collect posts.
          </p>
        </div>
      ) : (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {posts.map((post) => (
            <PostCard key={post.id} post={post} />
          ))}
        </div>
      )}

      {/* Pagination */}
      {data && data.total > 0 && (
        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          <p className="text-sm text-muted-foreground">
            {data.total} post{data.total === 1 ? '' : 's'}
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
    </div>
  )
}

function PostCard({ post }: { post: Post }) {
  return (
    <div className="flex flex-col overflow-hidden rounded-lg border">
      <div className="relative aspect-square">
        <PostThumbnail
          post={post}
          className="size-full"
          placeholder="Text post"
        />
        <Badge variant="secondary" className="absolute left-2 top-2 capitalize">
          {post.media_type}
        </Badge>
      </div>
      <div className="flex flex-1 flex-col gap-2 p-3">
        <p className="line-clamp-2 text-sm">{post.caption ?? '—'}</p>
        <div className="mt-auto flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
          <Stat icon={<Heart className="size-3.5" />} value={post.likes} />
          <Stat
            icon={<MessageCircle className="size-3.5" />}
            value={post.comments}
          />
          <Stat icon={<Share2 className="size-3.5" />} value={post.shares} />
          {post.views > 0 && (
            <Stat icon={<Eye className="size-3.5" />} value={post.views} />
          )}
        </div>
        <p className="text-xs text-muted-foreground">
          {formatDate(post.published_at)}
        </p>
      </div>
    </div>
  )
}

function Stat({ icon, value }: { icon: React.ReactNode; value: number }) {
  return (
    <span className="inline-flex items-center gap-1">
      {icon}
      {formatCount(value)}
    </span>
  )
}
