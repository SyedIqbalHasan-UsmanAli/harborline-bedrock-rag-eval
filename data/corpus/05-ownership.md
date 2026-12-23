# Harborline ownership register

This fictional register lists who owns each Harborline API family and how to escalate.

## API families

| API family | Owning team | Primary on-call alias |
| --- | --- | --- |
| Payments API | Ledger Guild | payments-oncall@harborline.example |
| Identity Gateway | Keystone | identity-oncall@harborline.example |
| Partner Gateway | Harbor Edge | edge-oncall@harborline.example |
| Rate limit service | Traffic Control | traffic-oncall@harborline.example |
| Settlement APIs | Ledger Guild | settlements-oncall@harborline.example |

The Payments API owner is Ledger Guild. The Identity Gateway owner is Keystone. Harbor Edge owns Partner Gateway routing, TLS termination, and version-header enforcement. Traffic Control owns quota configuration and `429` behavior.

## Escalation

If the primary on-call has not acknowledged a SEV-1 page within 10 minutes, page the secondary on-call for that team. If there is still no acknowledgement after 20 minutes, escalate to the platform duty manager.

Ownership questions that are not incidents go to the owning team's weekly office hours. Cross-family changes, such as a Payments API change that alters Partner Gateway headers, need written agreement from both owners before release.

## What owners must keep current

Each owner maintains the runbook link, the supported `Harbor-Version` values, the client-id inventory, and the deprecation dates for that family. An unowned API cannot be published on the Partner Gateway.
