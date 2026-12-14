# AI tool permissions and human authority

## Document responsibility

This is the capability map for graphs, assistant requests and financially sensitive
operations. It owns explanatory boundaries, not a runtime permission registry or
new policy. It depends on [principal permissions](../../src/marketing_ai/domain/identity/permissions.py),
[assistant routing](../../src/marketing_ai/application/assistant/router.py),
[LLM port](../../src/marketing_ai/infrastructure/llm/provider.py) and
[PROJECT_CONTEXT](../../PROJECT_CONTEXT.md). Backend/frontend reviewers use it;
[tool misuse tests](../../tests/security/ai/test_assistant_tool_permissions.py),
[prompt-injection tests](../../tests/security/ai/test_prompt_injection.py) and
[P24 checks](../../tests/test_p24_documentation.py) verify its contracts.

## Identity, capability and ownership are separate

The verified principal supplies seller/user and roles. `ads_viewer` grants read;
`ads_manager` grants read/manage; `ads_approver` grants read/approve; `ads_admin`
grants all named advertising permissions. Platform administration additionally
requires its explicit identity flag. A role name in user text, generated JSON,
thread history or tool arguments grants nothing. Owning a thread does not imply
owning a referenced campaign. Queries need seller scope on every lookup, including
operation receipts, approvals, account links and downstream commerce reads.

## Actual assistant intent allowlist

| Intent | Capability | Action and resource boundary |
|---|---|---|
| `explain_campaign` | ads.read | read one authorized existing campaign; no diagnosis model or mutation |
| `start_proposal` | ads.read + ads.manage | authorized proposal-generation command; save suggestion, never approve/publish |
| `inspect_metrics` | ads.read | authorized campaign analytics for a valid date window; missing facts stay missing |
| `list_recommendations` | ads.read | read saved advisory diagnosis/recommendations; no automatic new analysis or action |

Only start-proposal accepts a nested proposal command. Other intents require a
campaign ID; only inspect-metrics accepts dates. Text/history cannot switch the
intent. There is no free-chat fifth intent or assistant approve/publish/pause/resume/
budget tool. See [SSE conventions](../api/conventions.md) for durable failure/replay.

## Graph and provider permissions

Proposal graph first loads authorized context in application code. Its provider
request declares the read-only `authorized_campaign_context` descriptor. The
[ReadOnlyTool type](../../src/marketing_ai/infrastructure/llm/provider.py) rejects
write access. This tuple is metadata, not an executable agent/tool dispatcher.
The concrete structured provider does not expose arbitrary tool callbacks, a shell,
a database, OAuth vault, MCP write endpoint or raw token. Analysis supplies an empty
tool tuple and sanitized aggregate evidence. Neither graph can publish remotely.

A narrow descriptor is only part of safety: never add an executable write dispatcher
behind it. Model output is untrusted data validated by strict schemas, material
constraint equality, business policy and analysis grounding. Recommendations are
statements for review, never commands with standing authority.

## Human-sensitive operations: required contract and current gaps

| Operation | Current path | Safety requirement / limitation |
|---|---|---|
| Request proposal approval | manage capability, deterministic policy, tenant draft | request does not grant approval |
| Decide proposal approval | approve capability, exact stored hash/revision and expiry | explicit `APPROVE`/`REJECT`; user text is not a decision |
| Publish proposal | manage capability, stored approval, SQL claim, revalidation, write barrier, gateway | creates PAUSED objects; approval-consumption persistence defect still blocks release |
| Pause/resume campaign | manage capability, tenant published view, account credential, write barrier, provider result | current shared action core lacks a fresh action-specific approval/stock/budget validation and durable action receipt; do not advertise complete financial safety |
| Change budget | no public mutation route | recommendation is advisory; do not invent an API or implement automation in docs |
| Global write control | ads.admin plus platform-admin flag, expected version | operator intervention is audited; disabling cannot undo already sent writes or stop existing spend |
| Reconciliation | trusted runner uses persisted seller/execution/approval and scoped remote reads | unknown outcome must be investigated before retry; scheduler wiring is absent |

The binding requirement is explicit exact-payload human authorization, deterministic
current eligibility, idempotency and audit before sensitive writes. The current
pause/resume implementation is not equivalent to that complete protocol. Its keyed
upstream request and observed-state replay do not provide a SQL action-payload ledger.
These are source-confirmed gaps in
[CampaignStatusAction](../../src/marketing_ai/application/campaigns/pause.py), not a
new P24 implementation. Keep live mutation disabled pending reviewed fixes and real
acceptance. See [readiness](../architecture/production-readiness.md).

## Threats and safe outcomes

Cross-seller references must be scoped not-found before data/tool use. Expired
credentials deny new work; disconnect invalidates local connection/credential use,
not spending on Meta. An altered proposal/hash/version/expiry requires revalidation
and appropriate fresh approval. Changing model context must never silently replace
the payload the human reviewed. A graph node named approval or a successful SSE
status is not a grant.

Timeout, malformed provider result, cancellation after dispatch or failed final
SQL commit may leave remote effects. Preserve execution/remote IDs and reservations;
no new-key blind retry, fake success, or unapproved compensating write. Redis locks
and LLM assurances do not replace SQL authority. If SQL cannot be reached, fail
closed. If read data is missing, say unavailable/insufficient data instead of inventing
stock, profit or recommendations.

## Extending a capability

Before adding an intent/tool, review whether it is read-only or financially sensitive,
which server-side identity/ownership checks precede it, its typed input/result/error
boundary, transactional evidence, replay behavior, dependency deadlines and exact
human decision. Add permission/foreign-resource/misuse/cancellation tests before
exposure. A runtime code change and relevant ADR are needed; editing this Markdown
or expanding a system prompt cannot create a permission. V1/V2 automation remains
outside MVP and cannot waive approval merely because recommendation quality improves.
