import { useState } from 'react'
import { Play } from 'lucide-react'
import { proxiedImage } from '@/lib/media'
import { cn } from '@/lib/utils'
import type { Post } from './types'

/**
 * Post thumbnail served through the media proxy, with a play badge on video
 * posts (so they're distinguishable from images) and a text placeholder when
 * there is no media. Sizing/rounding come from `className` on the container.
 */
export function PostThumbnail({
  post,
  className,
  placeholder = 'Text',
}: {
  post: Pick<Post, 'media_type' | 'media_url' | 'thumbnail_url' | 'caption'>
  className?: string
  placeholder?: string
}) {
  const [failed, setFailed] = useState(false)
  const isVideo = post.media_type === 'video'
  // On load failure (e.g. TikTok covers the CDN won't serve, or expired URLs),
  // fall back to the placeholder instead of a broken image.
  const image = failed ? undefined : proxiedImage(post.thumbnail_url ?? post.media_url)
  return (
    <div className={cn('relative overflow-hidden bg-muted', className)}>
      {image ? (
        <img
          src={image}
          alt={post.caption ?? ''}
          loading="lazy"
          onError={() => setFailed(true)}
          className="size-full object-cover"
        />
      ) : (
        <div className="flex size-full items-center justify-center text-xs text-muted-foreground">
          {isVideo ? 'Video' : placeholder}
        </div>
      )}
      {isVideo && (
        <span className="pointer-events-none absolute bottom-1 right-1 flex items-center justify-center rounded-full bg-black/60 p-1">
          <Play className="size-3 fill-white text-white" />
        </span>
      )}
    </div>
  )
}
