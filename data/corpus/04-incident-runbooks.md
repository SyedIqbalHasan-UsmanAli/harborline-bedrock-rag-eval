# Harborline incident runbooks

These runbooks are fictional operating procedures for the Harborline API platform.

## Severity

Declare SEV-1 when the platform-wide 5xx rate is above 5 percent for 5 minutes, when authentication fails closed for all callers, or when a settlement API is unavailable. Declare SEV-2 when a single API family is impaired but a workaround exists.

## First steps for any SEV-1

1. Declare the incident in Harborline Status and name an incident commander.
2. Page the primary owner of the failing API family.
3. Freeze non-essential deploys.
4. Post a customer-facing status update within 10 minutes, then every 15 minutes until recovery.

The first technical action is to identify whether the failure is at the Partner Gateway, the Identity Gateway, or a single API service. Do not restart random services before that split is known.

## Identity Gateway introspection failures

If token introspection is failing, keep fail closed behavior. Confirm Identity Gateway health, check certificate expiry for the introspection client, and fail traffic away from unhealthy instances. Do not disable authentication, and do not switch production callers to sandbox API keys.

## Rollback

Rollback uses the previous approved task definition through the platform deploy tool. SSH changes on production hosts are not an approved rollback path. After rollback, watch 5xx rate, p99 latency, and `auth.introspection_unavailable` for 20 minutes.

## Communications and close

The incident commander owns status updates. The API owner owns the technical narrative. Close a SEV-1 only after the error budget burn has stopped and a follow-up review is scheduled within 3 business days.
