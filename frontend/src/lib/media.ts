// Route social-CDN images through the backend proxy. Instagram/TikTok/etc.
// block cross-origin hotlinking, so a raw <img src="https://...cdninstagram...">
// fails in the browser; the backend fetches it server-side and streams it back.

const API_BASE = import.meta.env.VITE_API_URL ?? 'http://localhost:8010'

/**
 * Return a same-origin proxied URL for a remote CDN image, or the input
 * unchanged for empty/relative/data URLs.
 */
export function proxiedImage(
  url: string | null | undefined,
): string | undefined {
  if (!url) return undefined
  if (!/^https?:\/\//i.test(url)) return url // data:/relative — leave as-is
  return `${API_BASE}/api/v1/media/proxy?url=${encodeURIComponent(url)}`
}
