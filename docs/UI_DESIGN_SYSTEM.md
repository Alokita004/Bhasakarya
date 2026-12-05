# UI design system

The [visual reference](../references/Gemini_Style_UI.png) uses a left navigation rail, a conversation column, and a right operational context panel. Adapt its charcoal surfaces, soft blue-purple-pink highlights, rounded controls, and emphasis on the waveform. Use an original BhashaKarya wordmark and iconography. Display provider status only when backed by the configured runtime.

## Navigation

| Path | Screen |
| --- | --- |
| `/login` | Firebase sign-in, environment indicator and recovery feedback |
| `/overview` | Plant picker, recent actions, work-order counts, supervisor queue |
| `/live` | Bhasha Live voice workspace, transcript, operational context and activity |
| `/inventory` | Part lookup, per-warehouse availability and freshness |
| `/work-orders` | Work-order status, detail and receipts |
| `/transfers`, `/procurement` | Transfer fulfillment and purchase-requisition request records |
| `/approvals` | Verified supervisor queue, review and audit events |
| `/knowledge` | Scoped document search, citations and versioned detail |
| `/settings` | Language, theme and audio choices, scope and diagnostic status |

## Workspace layout

Desktop uses a navigation rail, fluid conversation area and 320–380 px context column. Tablet compacts navigation and moves context into a drawer. Mobile uses a single transcript column, a context sheet and a bottom composer respecting safe areas. Keep the focused action, confirmation, and receipt in the transcript. Bring activity, failures and scoped audit drill-down into relevant task and record screens.

The context panel shows asset ID, plant, alarm and recent history, followed by warehouse stock and dated citation cards. The composer has a large mic target, waveform and keyboard alternative. Indicate listening, responding, interrupted, reconnecting and offline with labels. Reflow or wrap in Hindi and Hinglish. Use language tags where known and announce final turns and status with a polite live region.

## Tokens

| Token | Dark | Light |
| --- | --- | --- |
| Canvas | `#131314` | `#F5F6FA` |
| Surface | `#201F20` | `#FFFFFF` |
| Elevated | `#353436` | `#E7EAF3` |
| Text | `#E5E2E3` | `#232531` |
| Muted text | `#C3C6D0` | `#51596C` |
| Primary | `#A8C7FA` | `#365C98` |
| Secondary | `#D0BCFF` | `#6844A4` |
| Tertiary | `#FFADD8` | `#A83B72` |
| Outline variant | `#43474F` | `#AFB7C9` |

Use blue, purple and pink accents for focus and waveforms. Keep body text on solid backgrounds. Use Inter or system sans and a Noto Sans Devanagari fallback. Set body text to 16 px, secondary text no smaller than 14 px, spacing to a 4 px rhythm, cards to 16 px radius and prominent controls to 24 px or pill shapes. Provide at least 44 px interactive controls, visible keyboard focus, semantic labels and reduced-motion support. Validate WCAG AA text and non-text contrast in both themes during frontend implementation.

## Action and connection states

| State | UI behavior |
| --- | --- |
| Proposed | Show exact action, quantity, asset, source/destination, approval requirement and Confirm/Cancel buttons. |
| Corrected, expired or invalidated | Clear the confirmation control and show the reason near the affected proposal. |
| Awaiting approval | Show requester, draft context and pending state. Scoped supervisor review displays approve/reject and reason field. |
| Succeeded | Show server receipt with record ID, timestamp, status link and synthetic/enterprise marker. |
| Rejected, cancelled or failed | Show actionable server reason. Retriable network errors support refresh or same-key retry. |
| Stock unknown or sources missing | Display unknown values and clarification or retry. Never render stock failure as zero. |
| Mock, disconnected or audio denied | Use persistent demo/mock indicators where applicable. Offer typed input and recoverable reconnect. |

The waveform reflects capture/playback state without creating an audio-quality claim. Entering sensitive actions through voice must include read-back and deliberate confirmation, with keyboard equivalents.

P006 uses the approved [Gemini Cognitive Dark Stitch specification](../references/stitch_export/stitch_bhashakarya_enterprise_ai_platform/gemini_cognitive_dark/DESIGN.md). Plus Jakarta Sans and JetBrains Mono are bundled locally. The desktop shell collapses from a labeled rail to icon navigation and then a mobile navigation drawer. Actual request states and backend activity replace the export's simulated counters, signatures and telemetry. [Screen conversion details](FRONTEND_IMPLEMENTATION_REPORT.md)
