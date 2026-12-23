# Harborline rate limits

Harborline applies per-client rate limits at the Partner Gateway. Limits are counted on a rolling 60-second window. This document is fictional platform policy.

## Tiers

| Tier | Sustained limit | Burst allowance |
| --- | --- | --- |
| Sandbox | 30 requests per minute | 10 extra requests |
| Partner | 120 requests per minute | 40 extra requests |
| Internal | 600 requests per minute | 100 extra requests |

The default tier for an approved external partner is Partner. Internal Harborline services use the Internal tier. Sandbox credentials cannot be raised above the Sandbox tier.

## Burst behavior

The burst allowance is a short spike budget on top of the sustained limit. When a client exceeds the burst allowance, the gateway returns `429` immediately. Harborline does not queue overflow requests.

A `429` response includes `Retry-After` in seconds and the headers `Harbor-RateLimit-Limit`, `Harbor-RateLimit-Remaining`, and `Harbor-RateLimit-Reset`. Clients must honor `Retry-After` and apply jitter. Immediate retries without backoff are treated as abusive traffic.

## Quota identity

Limits are applied to the authenticated client id, not to the source IP address. Two services that share a client id share a quota. A partner that needs a higher Partner-tier limit must file a capacity request with Traffic Control; owners may not raise limits in application code.

## Load tests

Load tests against production require a dedicated client id and a written window from Traffic Control. Load tests that reuse a production partner client id will consume that partner's quota and can trigger `429` responses for live traffic.
