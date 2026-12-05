# P008.4 voice-to-action workflows

## Windows startup

Start each service from the repository root in its own PowerShell terminal. Use the same demo Firebase environment and the saved backend-only Gemini key. For the validated local Firebase component fallback:

```powershell
& ./scripts/firebase_local.ps1 -UseFirestoreFallback -ImportPath emulator-data/p002-p003-verified
```

```powershell
. ./scripts/demo_env.ps1
$env:AGENT_PROVIDER = 'gemini_live'
$env:FRONTEND_ORIGINS = 'http://127.0.0.1:5173,http://localhost:5173'
& ./.venv/Scripts/python.exe -m backend.app
```

```powershell
npm --prefix frontend run dev
```

Open [BhashaKarya](http://127.0.0.1:5173) and use a seeded employee and the ignored local demo password file. For stock workflows, the original snapshot may be stale. The isolated demo uses fresh synthetic inventory observations and preserves the default database. Keep the emulators running and use these two additional terminals:

```powershell
. ./scripts/demo_env.ps1
$env:AGENT_PROVIDER = 'gemini_live'
& ./.venv/Scripts/python.exe ./scripts/frontend_e2e_api.py
```

```powershell
$env:VITE_BACKEND_URL = 'http://127.0.0.1:8001'
& ./frontend/node_modules/.bin/vite.cmd frontend --port 5174 --strictPort
```

Open [the isolated demo](http://127.0.0.1:5174). Use the Technician preset for `emp-001@bhashakarya.example` and Supervisor preset for `emp-004@bhashakarya.example`. Stop each owned process with Ctrl+C. The isolated API clears its temporary fixture records on graceful shutdown.

## Demonstration

1. In **Bhasha Live**, select **C-07** and click **Start native voice**. Ask for the conveyor overheating procedure or spare-part availability. Finish speaking, then open a returned source or inspect the warehouse rows.
2. For a write, enable **Allow one proposal** for the next turn. Say “C-07 has a conveyor overheating alarm. Check the maintenance history and SOP, then prepare a routine inspection work order.” Check the parameters and click **Confirm request**. Listen to or replay the Gemini acknowledgement, open the real receipt, and follow **Open business record**.
3. For reservation ask for two **SP-002** units at **WH-A-01** on C-07. For transfer ask for one **SP-001** at **WH-A-01** on C-07. For procurement select **P-02** and ask for two **SP-004** units at **WH-A-01** with a reason. Review the actual plan before confirming. If supported by the selected case, ask about alternatives. For C-08, **SP-005** can evaluate the approved **SP-006** scenario. An approved substitute still requires review.
4. A transfer or procurement confirmation displays **Awaiting supervisor review**. This existing policy creates the operational transfer or procurement record at approval. Before approval, the durable identifier is the action ID. Sign in as Supervisor, open **Supervisor Approvals**, review the parameters, enter a comment and approve or reject. Only approval with successful execution produces a receipt.
5. In **Overview**, **WOW Moment of the Day** surfaces the newest accessible completed voiced workflow for the current UTC date. It shows the measured time from input start to commit, actual evidence counts, and a record link. For requests requiring review, elapsed time includes the wait. No estimated savings or ROI are displayed.
6. Use the displayed **Cancel request** control before execution. Change equipment or submit **Apply quantity correction** for an unconfirmed stock draft to invalidate it. If the socket fails, use **Recover latest voice action** or look up the persisted action by ID. Retrying does not execute an additional transaction.

## Status and acknowledgement

Ask for a work order, transfer or procurement status by action/record ID or ask for recent requests of a kind. The dispatcher reads actual authorized states. Scoped records link to their detail views. Actions can be opened for their existing controls. Spoken instructions to cancel or approve are handled through the authenticated controls.

After a visible transition, Bhasha Live obtains a separate short Gemini audio acknowledgement. FastAPI reloads the action and verifies matching persisted business data when committed. The model receives read-only facts and a localized sentence. A transcript mismatch allows one synthesis retry inside the same time limit. Playback requires a verified transcript. The app uses actual state, receipt ID and database links as authority. A queued action, rejection or failure has no committed receipt. The **Hear status** control can recover an audio acknowledgement after a browser or provider failure.
