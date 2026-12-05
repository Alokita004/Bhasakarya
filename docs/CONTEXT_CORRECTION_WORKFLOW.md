# Business context correction

An explicit corrected asset code resolves within the session’s plant. A spoken quantity updates the requirement. A locally authorized warehouse can change the destination. Moving to another plant requires authorization and selecting that plant to open its own scoped conversation. A request to repeat or clarify keeps the current context and current valid proposal.

The voice dispatcher canonicalizes compact spoken part and warehouse IDs such as SP006 and WHA-01 before using the existing scoped catalog and inventory checks. A follow-up recommendation must use any corrected quantity and destination verified in that turn.

The transaction records the old and new revision and reason, updates the session, invalidates matching active proposals, and writes the audit events. The same revision and input guard are rechecked at proposal and confirmation. A correction that wins transaction ordering makes the old confirmation unusable. If confirmation commits first, its record remains committed. Supervisor review uses the established approval workflow.

The native correction tool can cancel a single current, owner-scoped, unconfirmed draft after an explicit supported cancellation phrase in the provider’s input transcript. For ambiguous cases use **Cancel request**. Review and confirmation still require the corresponding visual controls.

After losing the connection, **Recover latest voice action** reloads the owner’s authoritative revision and selects only an action at that revision. Older invalidated cards are available for reference. No microphone recording or transcript is persisted by this workflow.
