# Three-minute BhashaKarya recording

Open the [hosted app](https://bhashakarya-hackathon.web.app) and check the [release report](FINAL_RELEASE_REPORT.md) for the serving mode. Sign in before recording so the footage never shows passwords or clipboard history. The deployed accounts are synthetic.

| Role | Work email |
| --- | --- |
| Technician | `emp-001@bhashakarya.example` |
| Supervisor | `emp-004@bhashakarya.example` |
| Administrator | `emp-005@bhashakarya.example` |

From the original Windows account that provisioned the demo, run one command from the repository root. The existing password goes to the Windows clipboard. Paste it into the matching Firebase sign-in and immediately clear the clipboard. The setup uses the existing operator's DPAPI-protected vault.

```powershell
& ./.venv/Scripts/python.exe scripts/final_demo_controls.py copy-password technician
# For the other roles, replace technician with supervisor or administrator.
Set-Clipboard -Value ''
```

## Recording sequence

| Time | What to show and say |
| --- | --- |
| 0:00–0:20 | “When a conveyor overheats, the technician needs the right procedure, current stock, and authority to act. BhashaKarya puts those checks in one multilingual workspace.” Show Overview as Technician. |
| 0:20–1:05 | Open Bhasha Live and choose **C-07**. In a serving live release with an open recording slot, use **Start native voice**, say “Find the approved conveyor overheating procedure for C-07 and cite the source,” and choose **Finish speaking**. Open the source drawer if a citation is returned. In mock mode, type the same request and use **Use mock text agent**. Label that interaction as mock. |
| 1:05–1:40 | Demonstrate correction and stale-draft protection. Under the single reserved upstream slot, disconnect voice after the spoken answer and use the Equipment control to select **C-08**. To show invalidation clearly, first prepare a C-07 work-order draft from the equipment panel, leave it unconfirmed, and then select C-08. For a separately authorized two-generation rehearsal, enable **Interrupt by speaking** before starting and say during playback, “Correction. Change the equipment to C-08. Prepare a routine inspection work order for C-08. Check two SP-006 units without reserving stock.” That full live interruption consumes a second upstream connection. |
| 1:40–2:25 | Verify C-08 before preparing or selecting the replacement work order. Use **Confirm request** only on the fresh, correctly scoped draft. Show its receipt and open its work-order record. Show **WOW Moment of the Day** when a verified timeline appears. In the mock fallback, use the verified C-08 receipt if you want to avoid another synthetic write. An empty WOW card means no qualifying timed workflow for the current day and actor. |
| 2:25–2:45 | If time permits, use an already signed-in Supervisor tab to show **Supervisor Approvals**. Explain that transfer and procurement can require review. Open the queue without changing its items. |
| 2:45–3:00 | “Firebase Hosting serves the UI. Firebase Authentication verifies employees. Cloud Run handles the voice and authorization. Firestore keeps context, idempotency, inventory and audit records.” State the actual provider used in the footage. |

## Start and stop a reserved live recording

These commands use the already-authorized Google Cloud operator identity. Check the report first. The `open` command requires a serving live revision and exactly two used verification attempts. Prepare your physical headset, test the browser permission locally, and start recording before the single live turn. The application admits only the enrolled technician and opens at most one voice connection.

```powershell
& ./.venv/Scripts/python.exe scripts/final_demo_controls.py recording status
& ./.venv/Scripts/python.exe scripts/final_demo_controls.py recording open
```

Opening recording blocks new judge voice activity and waits for any active judge connection to drain before reporting the slot open. Wait for the command to finish before starting the recording's voice turn.

After the response, use **Disconnect voice** or close the tab, then lock recording again. The slot is charged when the provider connection is attempted. A disconnect or a new browser tab does not replenish it.

```powershell
& ./.venv/Scripts/python.exe scripts/final_demo_controls.py recording close
```

For a stable mock recording, skip the recording controls. The previously verified synthetic correction produced [this real Firestore work-order record](https://bhashakarya-hackathon.web.app/work-orders?record=record-act-6017031f42ba1d1f60406f4ba429f803). Explain that this was a managed-cloud mock correction and cite prior real Gemini audio as separate evidence. [Cloud evidence](CLOUD_E2E_TEST_REPORT.md)
