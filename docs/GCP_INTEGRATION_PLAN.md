# Google Cloud integration plan

Cloud setup is blocked by billing/setup. Activate resources only in an authorized environment after reviewing intended project, access and cost. Start with a sandbox containing synthetic data. Use a separate cloud configuration and frontend build. Clear local mode aliases and demo project variables from the cloud environment. Preserve the same domain contracts across modes.

| Capability | Local | Cloud |
| --- | --- | --- |
| Identity | Firebase Auth Emulator | Firebase Authentication and verified ID tokens |
| Business state | Firestore Emulator | Cloud Firestore with versioned rules and indexes |
| Knowledge | Local manifest and file retriever | Discovery Engine API search against Gemini Enterprise data store/application, Cloud Storage for versioned source bytes |
| Voice and reasoning | Mock AI provider | Gemini Live via Google Gen AI SDK on the Google Cloud stack |
| API and web | FastAPI and Vite | Cloud Run FastAPI and Firebase Hosting frontend |
| Secrets and observability | Local configuration and sanitized structured logs | Cloud IAM runtime identity, Secret Manager, Cloud Logging and trace correlation |

## Configuration and rollout

1. Verify billing/access, IAM permissions, supported Gemini model and region, and knowledge data residency. Confirm the staging and deployment project IDs. Record approval and service configuration before enabling anything.
2. Set `APP_MODE=cloud`, `FIREBASE_PROJECT_ID` and `GCP_PROJECT_ID` to the approved environment project. Unset emulator host values and frontend emulator URL. Set `DATABASE_PROVIDER=firestore_cloud`, `AUTH_PROVIDER=firebase_cloud`, `KNOWLEDGE_PROVIDER=discovery_engine`, and `AI_PROVIDER=gemini_live`. Configure `GEMINI_MODEL`, `GEMINI_LOCATION`, `CLOUD_STORAGE_BUCKET`, `GEMINI_ENTERPRISE_DATA_STORE` and `GEMINI_ENTERPRISE_SEARCH_APPLICATION`. Use full Discovery Engine resource names with a validated project/location/collection. Keep CMMS and inventory selectors on Firestore for the cloud demo baseline. Fail startup on mixed mode, demo project IDs, missing fields, or inconsistent browser/API configuration.
3. Configure Auth, rules/indexes and least-privilege runtime identities. Prefer Cloud Run application default credentials via the attached service account. Store future third-party secrets in Secret Manager. Validate users' role and plant entitlements on the API. Import synthetic fixtures only after checking target ID and authorization.
4. Publish versioned source objects and configure the Discovery Engine search application and data store. Ensure object references, citations and authorization map back to the approved manifest. Enforce backend scope even when the provider supports ACL filtering. Validate live audio format and interruption against the configured model. [Gemini Live audio streaming](https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/live-api/send-audio-video-streams) · [Gemini Enterprise data stores](https://docs.cloud.google.com/gemini/enterprise/docs/connectors/troubleshoot-data-stores)
5. Configure HTTPS frontend/API origins and WSS access. Route sockets directly to the configured Cloud Run backend origin. Bound session lifetime below the configured request timeout and test reconnect between instances. Keep authoritative context, ticket claims and actions in Firestore. Application authentication still applies at the public browser gateway. [Cloud Run WebSockets](https://docs.cloud.google.com/run/docs/triggering/websockets)
6. Gate rollout on live voice, citation permissions, C-07 execution, transaction/idempotency, cross-plant authorization and reconnect checks. Log provider, latency and outcomes with request IDs. Keep previous revisions for rollback and preserve schema compatibility. Drain sessions across rollout. Disable failing provider features explicitly while investigating, with no automatic production-to-local fallback.

Production CMMS/inventory integrations need customer authorization, least privilege, a verified source of truth, atomic reservation or equivalent vendor semantics, idempotency and reconciliation. A connector contract test and dry run precede any use with enterprise records. Hosted demo data remains synthetic even when cloud services are active.
