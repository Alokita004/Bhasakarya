# AUDIT-001 frontend control inventory

`WORKING` means an action’s intended local behavior was exercised. `PARTIALLY WORKING` means a smaller supported behavior was exercised. `NOT VERIFIED` indicates source inspection or incomplete interactive evidence. See [API and source mapping](API_INTEGRATION_MATRIX.md).

| Control | Status | Evidence or limitation |
| --- | --- | --- |
| Login and demo email presets | WORKING | Emulator sign-in and verified profile exercised. Preset buttons populate email only; password comes from the local operator. |
| Logout | WORKING | Technician signs out before supervisor sign-in. |
| New conversation | WORKING | Browser starts a fresh local conversation and clears the transcript. |
| Microphone start/stop | PARTIALLY WORKING | Local meter path exists and simulated denied permission preserves typing. Physical capture and spoken response remain unverified. |
| Text input and send | WORKING | C-07 search and missing-evidence response exercised. |
| Preferred language | PARTIALLY WORKING | Preference persists across a new conversation. Voice localization remains pending. |
| Theme switching | WORKING | Light theme persisted through refresh. Dark captured in desktop runs. |
| Camera | NOT IMPLEMENTED | A disabled control explicitly says camera identification is unavailable. |
| Document attachment | NOT IMPLEMENTED | Published document lookup is supported. Upload or attachment control is absent. |
| Inventory search and filtering | WORKING | Search narrowed the catalog to SP-002. Warehouse filtering showed the selected Plant A warehouse and hid Plant B. Other filter permutations and CSV contents remain outside browser assertions. |
| Reserve Stock | WORKING | Drawer prepares a real reservation and returns a committed receipt. |
| Request Transfer | WORKING | Confirmation creates a pending authorization; approval produces a committed receipt. |
| Request Procurement | WORKING | Confirmation queues review. Approved and rejected outcomes verified. |
| Create Work Order | WORKING | Proposal, confirmation, opening the record and dashboard refresh verified. |
| Confirm Action | WORKING | Browser confirmation and repeated-request behavior tested at API level. |
| Cancel Action | WORKING | Browser status and API check of absent operational record. |
| Approve / Reject | WORKING | Supervisor submits review reason. Success and rejection exercised. |
| View Request / business record | WORKING | Work-order record link and pending supervisor queue exercised. All record links share the same renderer. |
| View Knowledge Source | WORKING | Authorized displayed citation opens the correct document text. |
| Refresh status | NOT VERIFIED | Wired to the persisted action endpoint. No independent browser click assertion. |
| Retry dashboard | WORKING | Real data returned after removing a controlled transport fault. |
| Plant picker | NOT VERIFIED | Options come from verified profile. Test personas exercised here use a single plant. |
| WOW Moment — View Workflow | NOT IMPLEMENTED | No clickable workflow control. The dashboard states that verified timing is unavailable. |
| Google SSO | NOT IMPLEMENTED | Local email/password Auth is implemented. SSO is visibly unavailable. |

No tested control presents simulated approval or a synthetic success receipt as a committed business outcome.
