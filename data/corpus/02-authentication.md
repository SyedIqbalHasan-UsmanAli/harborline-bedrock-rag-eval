# Harborline authentication

This note describes how callers authenticate to Harborline APIs. It is a fictional internal standard for the Harborline platform.

## Production authentication

Service-to-service production traffic uses OAuth 2.0 client credentials. The caller requests a token from the Identity Gateway token endpoint and sends it as `Authorization: Bearer <access_token>`. Access tokens expire after 15 minutes. Refresh tokens are not issued for client-credentials grants.

API keys are allowed only in the sandbox environment. A production request that presents an API key is rejected with `401` and error code `auth.api_key_not_allowed`.

Settlement APIs additionally require mutual TLS. A valid bearer token without a registered client certificate is rejected with `401` and error code `auth.mtls_required`.

## Client secrets and rotation

Client secrets must be rotated every 90 days. The Identity Gateway accepts the current secret and the previous secret for 24 hours after rotation so callers can roll forward without downtime.

If a client secret or sandbox API key is compromised, the owning team must revoke it in the Harborline console within 15 minutes, issue a replacement credential, and open an access audit for the previous 7 days. Do not wait for the next scheduled rotation.

## Token introspection

Resource servers do not parse tokens locally. They call Identity Gateway introspection on every request. If introspection is unavailable, the resource server must fail closed and return `503` with error code `auth.introspection_unavailable`. Teams must not bypass authentication to keep traffic flowing.

## Common mistakes

Do not log bearer tokens or client secrets. Do not share a single client credential across unrelated services. Do not cache a positive introspection result for longer than 30 seconds. Sandbox credentials must never be copied into production configuration.
