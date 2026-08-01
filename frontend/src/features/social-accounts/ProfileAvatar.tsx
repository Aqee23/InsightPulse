import { useState } from 'react'
import { proxiedImage } from '@/lib/media'
import { cn } from '@/lib/utils'

/**
 * Profile avatar routed through the media proxy (same mechanism as post
 * thumbnails), with a placeholder fallback when the image is missing or fails to
 * load (e.g. an expired CDN URL). The raw CDN URL is never exposed to the
 * browser — only the same-origin proxy URL is used.
 */
export function ProfileAvatar({
  url,
  name,
  className,
}: {
  url: string | null | undefined
  name: string
  className?: string
}) {
  const [failed, setFailed] = useState(false)
  const src = failed ? undefined : proxiedImage(url)
  const initial = name.trim().charAt(0).toUpperCase() || '?'

  if (!src) {
    return (
      <div
        aria-label={name}
        className={cn(
          'flex shrink-0 items-center justify-center rounded-full bg-muted text-xs font-medium text-muted-foreground',
          className,
        )}
      >
        {initial}
      </div>
    )
  }

  return (
    <img
      src={src}
      alt={name}
      loading="lazy"
      onError={() => setFailed(true)}
      className={cn('shrink-0 rounded-full object-cover', className)}
    />
  )
}
