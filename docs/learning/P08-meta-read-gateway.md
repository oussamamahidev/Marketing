# P08: Read-only Meta gateway

P08 adds the first provider boundary for Meta advertising data. The application can list advertising accounts available through a seller’s connected credential and read insights for a campaign in one of those accounts. It does not publish, update, pause, resume, or otherwise mutate a Meta campaign.

The domain boundary is `MetaAdsGateway`. Its methods take a verified seller ID and an opaque credential reference, then return typed account or insight records. Provider tool names, HTTP payloads, bearer-token resolution, transport failures, retry behavior, and metrics stay inside the Meta Infrastructure adapter.

The MCP client exposes only two fixed operations: account discovery and campaign-insight retrieval. It has no method that accepts a caller-provided tool name. The client validates response shape before the gateway maps it. Authentication and provider permission failures become the controlled forbidden error; missing resources, rate limits, timeouts, unavailable dependencies, and malformed provider records have their corresponding existing application errors. It retries only transient read failures within the configured Meta transport retry ceiling.

A request must first pass signed platform identity and `ADS_READ` authorization. `ListAdAccounts` locates a connected credential only through the requesting seller’s connection rows. `GetCampaignInsights` first discovers accounts using that credential and rejects an account ID outside that discovered set as not found. Therefore an external account ID alone grants no cross-seller access.

A production deployment supplies `app.state.meta_ads_gateway` with a `MetaMcpGateway` composed from a protected credential resolver and the typed Meta MCP endpoint configuration. The gateway receives a fresh repository/session for each request. OAuth tokens are resolved only in Infrastructure and never appear in route input, output, logs, or model-facing data.

The P08 tests cover fixed transport shape, failure translation, bounded retry of transient reads, schema rejection, mapped records, cross-seller account rejection, authenticated API behavior, and malformed date input. The real PostgreSQL suite remains a regression check; P08 creates no persistence schema because it is read-only.
