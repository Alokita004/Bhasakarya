# Local hackathon demonstration

Run each command block in its own Windows PowerShell terminal from the repository root.

```powershell
& ./scripts/firebase_local.ps1 -UseFirestoreFallback -ImportPath emulator-data/p002-p003-verified
```

```powershell
. ./scripts/demo_env.ps1
$env:AGENT_PROVIDER = 'gemini_live'
& ./.venv/Scripts/python.exe ./scripts/frontend_e2e_api.py
```

```powershell
$env:VITE_BACKEND_URL = 'http://127.0.0.1:8001'
& ./frontend/node_modules/.bin/vite.cmd frontend --port 5174 --strictPort
```

Open [BhashaKarya](http://127.0.0.1:5174), select the Technician preset for `emp-001@bhashakarya.example` and use the ignored local demo password. The isolated API seeds current synthetic stock observations in its own named database and clears them at graceful shutdown. Close the isolated API and start it again for a new demonstration. Keep the default imported emulator data intact.

The browser-verified scenario uses C-07’s SP-002 conveyor belt and replaces it with C-08’s SP-006 roller guide. The fixture’s SP-001 temperature sensor belongs to C-07 and routes from WH-B-01 to WH-A-01. C-08 has its own compatible part list, so the correction names the intended SP-006 explicitly.

The isolated P009 preflight read back 0 SP-001 at WH-A-01, 4 at WH-B-01 and 5 SP-006 at WH-A-01. Confirm current values in the running demo before presenting. [Fixture read-back](../evaluation-results/p009/readback.json)

1. In **Inventory**, confirm that WH-A-01 reports no available SP-001, that the eligible remote option has one or more, and that WH-A-01 has at least two SP-006 units. In **Bhasha Live**, select C-07 and enable **Interrupt by speaking** and **Allow one proposal**. Say “C-07 has a conveyor overheating alarm. Find the maintenance procedure and stock. Prepare a transfer of one temperature sensor, SP-001, to WH-A-01. Explain the findings after preparing the draft.” Click **Finish speaking**. For a local reservation rehearsal, use the browser-verified SP-002 case.
2. Once you hear the answer, naturally interrupt with “Wait, correction. It is C-08, not C-07. Check the roller conveyor procedure and stock. Prepare a reservation of two SP-006 at WH-A-01.” Observe playback stop, the updated C-08 context, the obsolete card, and the refreshed recommendation.
3. After the new reply, review the replacement action and click **Confirm request**. Check the generated receipt, audible acknowledgement and linked reservation for C-08. Open **Overview**, expand **Workflow timeline**, and match its receipt to the committed record.
4. Close the isolated services with Ctrl+C when finished. For the regular app startup, use the [P008.4 workflow guide](VOICE_TO_ACTION_WORKFLOWS.md#windows-startup).

For secondary scenarios, rehearse a routine C-07 inspection work order, the SP-001 remote transfer, and a P-02/SP-004 procurement request. Follow the pending approval with the Supervisor preset. A queued request has no committed receipt. Complete an authorized approval and open the persisted record. [Secondary workflows](VOICE_TO_ACTION_WORKFLOWS.md#demonstration) · [Recovery guide](DEMO_RECOVERY_GUIDE.md)

## Physical microphone and speaker check

**Pending manual test.** Use normal Edge microphone permission and a physical device on the local demo. Keep the system volume comfortable and record only observations unless each participant separately consents to a specified recording retention period.

1. Choose the physical input and enable **Noise suppression and echo cancellation** in Settings. Allow the demo origin when Edge requests the microphone. Verify the browser's microphone indicator and the Windows input meter while speaking.
2. Follow the C-07 → C-08 scenario above with live speech. Check the input transcript, listen to real Gemini audio through headphones or speakers, and speak the correction while hearing the response. Check audible cut-off, equipment revision, obsolete draft status, and the replacement receipt and Overview timeline.
3. Repeat for English, Hindi and Hinglish with at least two conversational turns per trial. Use the matching correction utterances in the [corpus](../datasets/evaluation/p009_utterances.tsv). For the echo check, play a reply at normal level and remain silent, record any self-trigger, then use headphones as a separate condition if available.
4. Click **Disconnect voice** and verify that the tab's microphone indicator clears. Restart a session, send a new utterance and repeat the release check. Log each result in the [physical run template](../evaluation-results/p009/physical-device-template.csv).
5. Treat audible latency as unavailable unless a consented synchronized method measures both physical channels. Record visual or audible observations separately from the browser's digital stop metric.
