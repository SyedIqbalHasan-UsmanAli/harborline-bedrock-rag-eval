# Harborline API versioning

Harborline is a fictional enterprise API platform used by internal product teams and approved partners. This note is the source of truth for how public and internal HTTP APIs are versioned.

## Version identifier

Harborline uses date-based versions, not URL path versions. Clients send the version in the `Harbor-Version` request header. The current default version is `2026-03-01`. The previous supported version is `2025-09-01`.

New APIs must not put a version in the path. Existing path-versioned routes such as `/v1/payments` remain available only as compatibility aliases and resolve to `Harbor-Version: 2025-09-01`.

If a client omits `Harbor-Version`, the gateway applies the default version for that API family and returns `Harbor-Version` on the response so the client can see which contract was used.

## Breaking and non-breaking changes

A change is breaking when a correctly written client can fail or silently mis-handle a response. Breaking changes include removing a field, renaming a field, changing a field type, tightening validation, changing authentication requirements, and changing error codes for an existing failure.

Additive changes are non-breaking: new optional request fields, new response fields, and new endpoints. Clients must ignore unknown response fields.

Every breaking change requires a new date version. Teams may not ship a breaking change under an existing `Harbor-Version` value.

## Deprecation and sunset

The deprecation window is 180 days. When a version is deprecated, responses include `Harbor-Deprecated: true` and a `Harbor-Sunset` date. The sunset version `2025-01-15` stops accepting traffic on `2026-07-15`.

During the deprecation window the owning team must publish a migration note, keep the old contract passing contract tests, and notify partner contacts at day 0, day 90, and day 150.

## Compatibility aliases

Harborline may keep two versions live at the same time. Running `2025-09-01` and `2026-03-01` together is the expected state during a migration. Compatibility aliases must not invent behavior that the dated contract does not define.

## Review checklist

Before a version is published, the API owner confirms: header versioning is documented, breaking changes are listed, contract tests cover both the new version and the still-supported previous version, and the sunset date for any retiring version is recorded in the ownership register.
