# Social Data Providers

How InsightPulse collects live profile + post data for competitor social
accounts, and how to configure, extend, and operate it.

## Two independent axes

The system deliberately separates **what** we fetch from **where** it comes from:

- **Platform** — Instagram, TikTok, YouTube, X (live-capable); Facebook, LinkedIn (mock-only).
- **Vendor / source** — Apify, RapidAPI (third-party aggregators), or the deterministic Mock.

Business logic depends only on the `SocialProvider` port, so changing the vendor
is a configuration change — no code in the services, API, or frontend changes.

## Architecture

```
SyncService  ──▶  SocialProvider (port)
                       ▲
          ┌────────────┴───────────────┐
   MockSocialProvider           LiveSocialProvider
   (dev/tests, FB/LinkedIn)     (platform + a vendor source + mock fallback)
                                          │
                                          ▼
                                 SocialDataSource (vendor port)
                                          ▲
                             ┌────────────┴────────────┐
                       ApifyDataSource          (future: RapidAPI, official APIs)
                                          │ uses
                                          ▼
                                 ResilientHttpClient
                           (timeout · retry · 429 backoff · logging)
```

Key files (`backend/app`):

| Concern | File |
|---|---|
| Port (unchanged) | `application/interfaces/social_provider.py` |
| Vendor port | `application/interfaces/social_data_source.py` |
| Mock provider | `infrastructure/providers/mock_provider.py` |
| Live provider (+ fallback) | `infrastructure/providers/live_social_provider.py` |
| Resilient HTTP client | `infrastructure/providers/http_client.py` |
| Apify adapter | `infrastructure/providers/sources/apify_source.py` |
| Selection registry | `infrastructure/providers/registry.py` |

## Configuration (environment variables)

| Var | Values | Default | Purpose |
|---|---|---|---|
| `USE_MOCK_PROVIDER` | bool | `false` | Use the mock (dev only; rejected in production) |
| `SOCIAL_DATA_VENDOR` | `apify` \| `rapidapi` | `apify` | Which vendor backs the real provider |
| `APIFY_API_TOKEN` | secret | — | Apify credential |
| `RAPIDAPI_KEY` | secret | — | RapidAPI credential |
| `SOCIAL_HTTP_TIMEOUT_SECONDS` | int | `15` | Per-request timeout |
| `SOCIAL_HTTP_MAX_RETRIES` | int | `3` | Retry attempts on transient failures |

## Selection logic

Selection is strict and environment-based — the app never silently returns
synthetic data:

| Environment | `USE_MOCK_PROVIDER` | Credentials | Result |
|---|---|---|---|
| production | rejected if `true` | — | Real provider; **missing creds → 503** `provider_not_configured` |
| development | `true` | — | **Mock** (synthetic data) |
| development | `false` | present | Real provider |
| development | `false` | missing | **503** `provider_not_configured` |

Facebook and LinkedIn have no real vendor yet, so in real mode they raise
`provider_not_configured`; they return data only in mock mode. For local
development with the mock, set `USE_MOCK_PROVIDER=true` (the test suite enables it
explicitly in `conftest`).

## Setting up Apify (live data)

1. Create an Apify account and copy your API token.
2. Pick the Actors you want to run per platform (defaults, see the caveat below):
   - Instagram — `apify/instagram-profile-scraper`
   - TikTok — `clockworks/tiktok-scraper`
   - YouTube — `streamers/youtube-scraper`
   - X — `apidojo/tweet-scraper`
3. Set the environment (keep `USE_MOCK_PROVIDER` false so the real provider runs):
   ```
   USE_MOCK_PROVIDER=false
   SOCIAL_DATA_VENDOR=apify
   APIFY_API_TOKEN=apify_api_xxx
   ```
4. Sync an account — the real vendor is used.

> ⚠️ **Verify the actor field mappings.** Apify Actor output schemas differ per
> actor and change over time. The actor IDs and field mappings ship as
> best-effort defaults and are isolated in `_SPECS` and the `_<platform>_profile`
> / `_<platform>_posts` mappers in `apify_source.py`. Validate them against the
> Actors you actually run and adjust **only** those mappers. Unmappable
> responses raise `ProviderDataError`.

> ⏱️ **Latency.** Scraping takes seconds to minutes. The manual `/sync` runs it
> in a request thread; for production throughput, drive syncs from the background
> seam `SyncService.list_accounts_needing_sync` (a scheduler) instead of the
> request path.

## No synthetic data in production

There is **no runtime fallback to the mock**. When the real provider fails
(timeout, 5xx, rate limit, auth, unmappable data) the error propagates and the
API returns a 4xx/5xx — customers never receive synthetic data. Missing
credentials produce a clear `provider_not_configured` (503), not fake follower
counts. The mock is a separate, explicit, development-only provider
(`USE_MOCK_PROVIDER=true`, non-production only).

## Error handling

Vendor failures normalize into the `ProviderError` hierarchy and map to HTTP
status codes via the global handlers:

| Exception | HTTP | Code |
|---|---|---|
| `ProviderRateLimitedError` | 429 | `provider_rate_limited` |
| `ProviderAuthError` | 502 | `provider_auth_error` |
| `ProviderDataError` | 502 | `provider_data_error` |
| `ProviderUnavailableError` | 503 | `provider_unavailable` |
| `ProviderNotConfiguredError` | 503 | `provider_not_configured` |

The `ResilientHttpClient` retries transient failures (network, timeout, 5xx,
429 with `Retry-After`) with exponential backoff + jitter before surfacing these.

## Switching or adding a vendor

To add a vendor (e.g. RapidAPI or an official API):

1. Implement `SocialDataSource` (`supports`, `fetch_profile`, `fetch_posts`),
   returning the neutral `ProviderProfile` / `ProviderPost` shapes.
2. Register it in `registry._cached_source` under its `SOCIAL_DATA_VENDOR` value.
3. Set `SOCIAL_DATA_VENDOR` to the new value + its credential env var.

No other code changes — `LiveSocialProvider`, `SyncService`, the API, and the
frontend are untouched.

## Testing

The provider system is covered by fast, network-free tests:

- `tests/test_http_client.py` — retry/backoff/429/timeout/error mapping
- `tests/test_live_provider.py` — delegation + fallback policy
- `tests/test_apify_source.py` — Apify run flow + output mapping (canned responses)
- `tests/test_providers.py` — registry selection + config validation + error→status
- `tests/test_social_accounts.py` — `/sync` end-to-end: live failure → 503 (strict)
  or mock fallback → 200
