import { useState } from 'react'
import { Link, useSearchParams } from 'react-router'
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
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'
import { useAllPosts } from '@/features/posts/hooks'
import { MEDIA_TYPES } from '@/features/posts/types'
import type { MediaType, PostSortBy } from '@/features/posts/types'
import {
  PLATFORMS,
  PLATFORM_LABELS,
} from '@/features/social-accounts/types'
import type { Platform } from '@/features/social-accounts/types'

const PAGE_SIZE = 15
const ALL = 'all'

const SORT_LABELS: Record<string, string> = {
  published_at: 'Newest',
  likes: 'Most liked',
  comments: 'Most comments',
  views: 'Most viewed',
}
const SORT_OPTIONS: PostSortBy[] = ['published_at', 'likes', 'comments', 'views']

function formatCount(n: number): string {
  return Intl.NumberFormat('en', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(n)
}

function formatDate(iso: string | null): string {
  return iso ? new Date(iso).toLocaleDateString() : '—'
}

export default function PostsPage() {
  const [searchParams] = useSearchParams()
  const socialAccountId = searchParams.get('social_account_id')
  const competitorId = searchParams.get('competitor_id')
  const isDeepLinked = Boolean(socialAccountId || competitorId)

  const [platform, setPlatform] = useState<Platform | typeof ALL>(ALL)
  const [mediaType, setMediaType] = useState<MediaType | typeof ALL>(ALL)
  const [sortBy, setSortBy] = useState<PostSortBy>('published_at')
  const [page, setPage] = useState(1)

  const params = {
    page,
    page_size: PAGE_SIZE,
    sort_by: sortBy,
    sort_order: 'desc' as const,
    ...(platform !== ALL ? { platform } : {}),
    ...(mediaType !== ALL ? { media_type: mediaType } : {}),
    ...(socialAccountId ? { social_account_id: Number(socialAccountId) } : {}),
    ...(competitorId ? { competitor_id: Number(competitorId) } : {}),
  }
  const { data, isLoading, isError, refetch } = useAllPosts(params)

  const posts = data?.items ?? []
  const totalPages = Math.max(1, data?.pages ?? 1)

  return (
    <div className="mx-auto w-full max-w-6xl px-4 py-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Posts</h1>
        <p className="text-sm text-muted-foreground">
          Every post collected across your competitors&apos; accounts.
        </p>
      </div>

      {isDeepLinked && (
        <div className="mt-4 flex items-center gap-3 rounded-md border bg-muted/40 px-3 py-2 text-sm">
          <span>Filtered to a specific account.</span>
          <Link to="/dashboard/posts" className="font-medium hover:underline">
            Clear filter
          </Link>
        </div>
      )}

      {/* Filters */}
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <Select
          value={platform}
          onValueChange={(v) => {
            setPlatform((v as Platform | typeof ALL) ?? ALL)
            setPage(1)
          }}
        >
          <SelectTrigger className="w-40">
            <SelectValue placeholder="Platform" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value={ALL}>All platforms</SelectItem>
            {PLATFORMS.map((p) => (
              <SelectItem key={p} value={p}>
                {PLATFORM_LABELS[p]}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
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
          <SelectTrigger className="w-44">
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

      {/* Table */}
      <div className="mt-4 overflow-x-auto rounded-md border">
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead className="w-16">Image</TableHead>
              <TableHead>Caption</TableHead>
              <TableHead>Platform</TableHead>
              <TableHead className="text-right">Likes</TableHead>
              <TableHead className="text-right">Comments</TableHead>
              <TableHead className="text-right">Views</TableHead>
              <TableHead>Published</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {isError ? (
              <TableRow>
                <TableCell colSpan={7} className="py-10 text-center">
                  <p className="text-sm font-medium">Couldn&apos;t load posts.</p>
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
              [0, 1, 2, 3].map((i) => (
                <TableRow key={i}>
                  <TableCell colSpan={7}>
                    <div className="h-10 w-full animate-pulse rounded bg-muted/50" />
                  </TableCell>
                </TableRow>
              ))
            ) : posts.length === 0 ? (
              <TableRow>
                <TableCell colSpan={7} className="py-12 text-center">
                  <p className="text-sm font-medium">No posts found</p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    Sync an account to collect posts, or adjust the filters.
                  </p>
                </TableCell>
              </TableRow>
            ) : (
              posts.map((post) => {
                const thumb = (
                  <PostThumbnail post={post} className="size-12 rounded" />
                )
                return (
                  <TableRow key={post.id}>
                    <TableCell>
                      {post.media_type === 'video' && post.post_url ? (
                        <a
                          href={post.post_url}
                          target="_blank"
                          rel="noreferrer"
                          title="Watch original"
                        >
                          {thumb}
                        </a>
                      ) : (
                        <Link to={`/dashboard/posts/${post.id}`}>{thumb}</Link>
                      )}
                    </TableCell>
                    <TableCell className="max-w-xs">
                      <Link
                        to={`/dashboard/posts/${post.id}`}
                        className="line-clamp-2 hover:underline"
                      >
                        {post.caption ?? '—'}
                      </Link>
                      <div className="text-xs text-muted-foreground">
                        {post.competitor_name} · @{post.username}
                      </div>
                    </TableCell>
                    <TableCell>
                      <Badge variant="secondary">
                        {PLATFORM_LABELS[post.platform]}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      {formatCount(post.likes)}
                    </TableCell>
                    <TableCell className="text-right">
                      {formatCount(post.comments)}
                    </TableCell>
                    <TableCell className="text-right">
                      {post.views > 0 ? formatCount(post.views) : '—'}
                    </TableCell>
                    <TableCell className="text-sm text-muted-foreground">
                      {formatDate(post.published_at)}
                    </TableCell>
                  </TableRow>
                )
              })
            )}
          </TableBody>
        </Table>
      </div>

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
