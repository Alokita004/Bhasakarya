# Local demo recovery

| Symptom | Recovery and verification |
| --- | --- |
| Gemini quota or connection failure | Keep the action unconfirmed. Look for the sanitized provider error, allow service recovery, then use a fresh voice connection. The manual form and local knowledge remain available. Any mock session must remain explicitly labeled. |
| Microphone denied | Allow microphone for the exact loopback origin in Edge and check Windows microphone privacy settings. Reload, select the physical device, and start a fresh session. Typed requests remain available. |
| Audio blocked | Click **Start native voice** or the explicit **Hear status** control after allowing browser playback. Confirm the selected Windows output and audible media using a normal level. |
| Firebase emulators unavailable | Check the existing loopback emulator hub. Start or restore the named exported fixture using the documented fallback. Preserve the default snapshot. If startup reports an occupied port, check the already running service before starting a second copy. |
| FastAPI unavailable | Check the backend `/health` and `/ready` endpoints, then start the documented local API with its exact frontend Origin. Missing readiness indicates a dependency needs recovery. |
| Frontend build failure | Use the project lockfile and existing Node environment. Run `npm --prefix frontend run lint` and `npm --prefix frontend run build`, then serve the verified loopback frontend. |
| Temporary network interruption | Reconnect and choose **Recover latest voice action**. Verify the displayed context version and receipt or draft status before taking another action. |
| Inventory changed | Refresh the available stock and prepare a new proposal based on current inventory. The old confirmation may return a stock or context conflict. |
| Pending action expired | Refresh its final state and prepare a new, current proposal. Review the fresh details before confirming. |

For a clean rehearsal, restart only the isolated demo service from the [demo guide](HACKATHON_DEMO_GUIDE.md). Its temporary Firestore documents are cleaned on graceful shutdown. Preserve any shared emulator process in use by the running demo.
