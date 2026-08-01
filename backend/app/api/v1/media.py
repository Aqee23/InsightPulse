"""Image proxy: fetch whitelisted CDN images server-side and stream them.

Social-platform CDNs (Instagram/TikTok/etc.) block cross-origin hotlinking, so a
browser can't load their image URLs directly. This endpoint fetches them
server-side (which is allowed) and returns the bytes same-origin.

Security: a strict host whitelist prevents this from being used as an open proxy
(SSRF), and there is a response-size cap. The endpoint is intentionally
unauthenticated so it can be used directly in <img src="..."> (which cannot send
a bearer token); the whitelist is what keeps it safe.
"""

from urllib.parse import urlparse

import httpx
from fastapi import APIRouter, HTTPException, Query, Response, status

from app.core.logging import get_logger

log = get_logger(__name__)

router = APIRouter(prefix="/media", tags=["media"])

# Only these hosts (and their subdomains) may be proxied.
_ALLOWED_SUFFIXES = (
    "cdninstagram.com",
    "fbcdn.net",
    "tiktokcdn.com",
    "tiktokcdn-us.com",
    "ytimg.com",
    "twimg.com",
    "licdn.com",
)
_MAX_BYTES = 10 * 1024 * 1024  # 10 MB
_UA = "Mozilla/5.0 (compatible; InsightPulseImageProxy/1.0)"


def _host_allowed(host: str) -> bool:
    host = host.lower()
    return any(host == s or host.endswith("." + s) for s in _ALLOWED_SUFFIXES)


@router.get("/proxy", summary="Proxy a whitelisted CDN image (bypasses hotlink blocks)")
def proxy_image(
    url: str = Query(..., description="Absolute image URL on an allowed CDN host"),
) -> Response:
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid URL")
    if not _host_allowed(parsed.hostname):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Host not allowed")

    try:
        with httpx.Client(timeout=15, follow_redirects=True) as client:
            upstream = client.get(url, headers={"User-Agent": _UA})
    except httpx.HTTPError:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Upstream fetch failed") from None

    if upstream.status_code != 200:
        raise HTTPException(
            status.HTTP_502_BAD_GATEWAY,
            f"Upstream returned {upstream.status_code}",
        )

    content_type = upstream.headers.get("content-type", "")
    if not content_type.startswith("image/"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Not an image")

    content = upstream.content
    if len(content) > _MAX_BYTES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Image too large")

    return Response(
        content=content,
        media_type=content_type,
        headers={"Cache-Control": "public, max-age=86400"},
    )
