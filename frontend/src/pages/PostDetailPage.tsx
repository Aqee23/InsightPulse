import { Link, useParams } from 'react-router'
import {
  ArrowLeft,
  ExternalLink,
  Eye,
  Heart,
  MessageCircle,
  Share2,
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { PostThumbnail } from '@/features/posts/PostThumbnail'
import { Card, CardContent } from '@/components/ui/card'
import { AnalysisPanel } from '@/features/analysis/AnalysisPanel'
import { usePost } from '@/features/posts/hooks'
import { PLATFORM_LABELS } from '@/features/social-accounts/types'

function formatCount(n: number): string {
  return Intl.NumberFormat('en').format(n)
}

function formatDateTime(iso: string | null): string {
  return iso ? new Date(iso).toLocaleString() : '—'
}

export default function PostDetailPage() {
  const { postId } = useParams()
  const id = Number(postId)
  const { data: post, isLoading, isError } = usePost(id)

  const backLink = (
    <Link
      to="/dashboard/posts"
      className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
    >
      <ArrowLeft className="size-4" />
      Back to posts
    </Link>
  )

  if (isError) {
    return (
      <div className="mx-auto w-full max-w-4xl px-4 py-8">
        {backLink}
        <div className="mt-6 rounded-md border p-12 text-center">
          <p className="text-sm font-medium">Post not found</p>
        </div>
      </div>
    )
  }

  if (isLoading || !post) {
    return (
      <div className="mx-auto w-full max-w-4xl px-4 py-8">
        {backLink}
        <div className="mt-6 h-96 animate-pulse rounded-lg bg-muted/50" />
      </div>
    )
  }

  return (
    <div className="mx-auto w-full max-w-4xl px-4 py-8">
      {backLink}

      <div className="mt-4 flex flex-wrap items-center gap-2">
        <Badge variant="secondary">{PLATFORM_LABELS[post.platform]}</Badge>
        <Badge variant="outline" className="capitalize">
          {post.media_type}
        </Badge>
        <Link
          to={`/dashboard/social-accounts/${post.social_account_id}`}
          className="text-sm text-muted-foreground hover:underline"
        >
          @{post.username}
        </Link>
        <span className="text-sm text-muted-foreground">·</span>
        <Link
          to={`/dashboard/competitors/${post.competitor_id}`}
          className="text-sm text-muted-foreground hover:underline"
        >
          {post.competitor_name}
        </Link>
      </div>

      <div className="mt-6 grid gap-6 md:grid-cols-2">
        {/* Media */}
        <div className="flex flex-col gap-2">
          <PostThumbnail
            post={post}
            className="aspect-square w-full rounded-lg border"
            placeholder="Text post (no media)"
          />
          {post.post_url && (
            <a
              href={post.post_url}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-sm text-primary hover:underline"
            >
              {post.media_type === 'video' ? 'Watch original' : 'View original'}
              <ExternalLink className="size-3.5" />
            </a>
          )}
        </div>

        {/* Details */}
        <div className="flex flex-col gap-4">
          <div>
            <p className="text-xs text-muted-foreground">Caption</p>
            <p className="mt-1 text-sm">{post.caption ?? '—'}</p>
          </div>

          <div>
            <p className="text-xs text-muted-foreground">Engagement</p>
            <div className="mt-2 grid grid-cols-2 gap-3">
              <Stat icon={<Heart className="size-4" />} label="Likes">
                {formatCount(post.likes)}
              </Stat>
              <Stat icon={<MessageCircle className="size-4" />} label="Comments">
                {formatCount(post.comments)}
              </Stat>
              <Stat icon={<Share2 className="size-4" />} label="Shares">
                {formatCount(post.shares)}
              </Stat>
              <Stat icon={<Eye className="size-4" />} label="Views">
                {post.views > 0 ? formatCount(post.views) : '—'}
              </Stat>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <p className="text-xs text-muted-foreground">Published</p>
              <p className="mt-1 text-sm">{formatDateTime(post.published_at)}</p>
            </div>
            <div>
              <p className="text-xs text-muted-foreground">Collected</p>
              <p className="mt-1 text-sm">{formatDateTime(post.scraped_at)}</p>
            </div>
          </div>
        </div>
      </div>

      {/* AI analysis */}
      <AnalysisPanel postId={post.id} />

      {/* Raw JSON */}
      <div className="mt-8">
        <h2 className="text-sm font-semibold">Raw JSON</h2>
        <Card className="mt-2">
          <CardContent className="pt-6">
            <pre className="overflow-x-auto rounded-md bg-muted/60 p-4 text-xs leading-relaxed">
              {JSON.stringify(post, null, 2)}
            </pre>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

function Stat({
  icon,
  label,
  children,
}: {
  icon: React.ReactNode
  label: string
  children: React.ReactNode
}) {
  return (
    <div className="flex items-center gap-2 rounded-md border p-2">
      <span className="text-muted-foreground">{icon}</span>
      <div>
        <p className="text-sm font-semibold">{children}</p>
        <p className="text-xs text-muted-foreground">{label}</p>
      </div>
    </div>
  )
}
