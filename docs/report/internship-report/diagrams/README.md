# Native Eraser diagram package

The files contain native Eraser DSL with a documented first-line type header for `.eraserdiagram` files. In the web editor, select that diagram type and paste the body below the header. No diagram was rendered or exported through Eraser in this session; the report honestly shows pending-export frames.

Open a source in Eraser or the VS Code extension, review its layout, export PDF (preferred) or a clear PNG, and save the matching filename under `figures/architecture/`. Recompile `main.tex`; the figure macro replaces the frame automatically. Keep the editable source. No Mermaid, PlantUML or Graphviz conversion is used.

Official references: [architecture](https://docs.eraser.io/architecture-diagram-syntax), [flow chart](https://docs.eraser.io/flow-chart-syntax), [sequence](https://docs.eraser.io/sequence-diagram-syntax), [ERD](https://docs.eraser.io/erd-syntax), [file type headers](https://docs.eraser.io/using-the-vs-code-extension). Grammar review does not constitute successful renderer validation.

## Logical System Architecture and External Boundaries

**Purpose:** Connect browser/host, API, SQL/Redis, background processes and external contracts without implying accepted live providers.

**Editable complete DSL:** [system_architecture.eraserdiagram](eraser/system_architecture.eraserdiagram). Type: `cloud-architecture-diagram`.

**Source-code evidence:**

- `src/marketing_ai/main.py`
- `src/marketing_ai/runtime/integrations.py`
- `frontend/src/app/runtime.ts`
- `docker-compose.local.yml`

**Architectural explanation:** The monolith is one codebase with several processes. Solid arrows describe calls; dotted arrows describe queued dispatch. The LLM is separate from Meta financial authority. Orange external blocks are required integration contracts, not proof of operational connections.

**Report placement:** Chapter 3, Section 3.2.

**LaTeX integration after export:**

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.96\textwidth,height=0.68\textheight,keepaspectratio]{figures/architecture/system_architecture.pdf}
  \caption{Logical System Architecture and External Boundaries}
  \label{fig:system}
\end{figure}
```

Reference it with `Figure~\ref{fig:system}`. The main source already uses the matching figure macro and label; replace its pending export through the image file, rather than inserting a duplicate label.

## Backend Responsibilities and Adapter Boundaries

**Purpose:** Show actual layering, ports, infrastructure translation and concrete composition.

**Editable complete DSL:** [backend_architecture.eraserdiagram](eraser/backend_architecture.eraserdiagram). Type: `cloud-architecture-diagram`.

**Source-code evidence:**

- `src/marketing_ai/api/v1/router.py`
- `src/marketing_ai/api/v1/campaign_proposals.py`
- `src/marketing_ai/application/proposals/generate_ai_proposal.py`
- `src/marketing_ai/domain/advertising/meta_gateway.py`

**Architectural explanation:** Domain policy and domain ports are explicit. SQL/Meta implementations depend on contracts, while route composition constructs concrete adapters. The infrastructure-owned LLM contract and its actual graph import remain visible; the picture does not claim universal architectural purity.

**Report placement:** Chapter 3, Section 3.3.

**LaTeX integration after export:**

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.96\textwidth,height=0.68\textheight,keepaspectratio]{figures/architecture/backend_architecture.pdf}
  \caption{Backend Responsibilities and Adapter Boundaries}
  \label{fig:backend}
\end{figure}
```

Reference it with `Figure~\ref{fig:backend}`. The main source already uses the matching figure macro and label; replace its pending export through the image file, rather than inserting a duplicate label.

## Authorized Proposal Generation with Bounded Exits

**Purpose:** Trace input through current admission, context, graph, validation and new-draft persistence.

**Editable complete DSL:** [proposal_workflow.eraserdiagram](eraser/proposal_workflow.eraserdiagram). Type: `flow-chart`.

**Source-code evidence:**

- `src/marketing_ai/application/proposals/generate_ai_proposal.py`
- `src/marketing_ai/ai/graphs/campaign_creation.py`
- `src/marketing_ai/ai/nodes/load_context.py`
- `src/marketing_ai/ai/nodes/approval.py`

**Architectural explanation:** The existing successful-usage check is identified without upgrading it to atomic accounting. Existing intent can replay; changed payload conflicts. Context/provider/validation failures exit explicitly. The approval marker ends the graph and does not wait natively for a human.

**Report placement:** Chapter 2, Section 2.7; discussed in Chapter 4.6.

**LaTeX integration after export:**

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.96\textwidth,height=0.68\textheight,keepaspectratio]{figures/architecture/proposal_workflow.pdf}
  \caption{Authorized Proposal Generation with Bounded Exits}
  \label{fig:generation}
\end{figure}
```

Reference it with `Figure~\ref{fig:generation}`. The main source already uses the matching figure macro and label; replace its pending export through the image file, rather than inserting a duplicate label.

## Approval-Bound Publication and Ambiguous Outcomes

**Purpose:** Separate human decision, three local commit boundaries and uncertain remote effects.

**Editable complete DSL:** [publication_sequence.eraserdiagram](eraser/publication_sequence.eraserdiagram). Type: `sequence-diagram`.

**Source-code evidence:**

- `src/marketing_ai/application/proposals/request_approval.py`
- `src/marketing_ai/application/proposals/decide_approval.py`
- `src/marketing_ai/application/campaigns/publish.py`
- `src/marketing_ai/api/v1/campaign_proposals.py`

**Architectural explanation:** The diagram describes source mechanics when authorized inputs exist; canonical independent review is still blocked. No line spans SQL and Meta as one transaction. Unknown or partial results preserve reconciliation state and known progress. A final commit failure remains a recovery case.

**Report placement:** Chapter 3, Section 3.10; discussed in Chapter 4.6.

**LaTeX integration after export:**

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.96\textwidth,height=0.68\textheight,keepaspectratio]{figures/architecture/publication_sequence.pdf}
  \caption{Approval-Bound Publication and Ambiguous Outcomes}
  \label{fig:publication}
\end{figure}
```

Reference it with `Figure~\ref{fig:publication}`. The main source already uses the matching figure macro and label; replace its pending export through the image file, rather than inserting a duplicate label.

## Durable Entities and Actual Foreign Keys

**Purpose:** Represent all 15 application tables using actual keys and selected attributes.

**Editable complete DSL:** [database_erd.eraserdiagram](eraser/database_erd.eraserdiagram). Type: `entity-relationship-diagram`.

**Source-code evidence:**

- `src/marketing_ai/infrastructure/database/models/campaigns.py`
- `src/marketing_ai/infrastructure/database/models/executions.py`
- `src/marketing_ai/infrastructure/database/models/assistant.py`
- `migrations/env.py`

**Architectural explanation:** Composite observation/assistant foreign keys use one entity-level edge each; comments name their scope rather than inventing independent foreign keys for each column. The idempotency/execution link is unique on the child: an execution can have zero or one such record; Eraser's simple one-to-one connector does not encode optionality. Seller/key, account and snapshot uniqueness are described in the report. Audit/notification logical object references have no fabricated SQL edges.

**Report placement:** Chapter 3, Section 3.7.

**LaTeX integration after export:**

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.96\textwidth,height=0.68\textheight,keepaspectratio]{figures/architecture/database_erd.pdf}
  \caption{Durable Entities and Actual Foreign Keys}
  \label{fig:erd}
\end{figure}
```

Reference it with `Figure~\ref{fig:erd}`. The main source already uses the matching figure macro and label; replace its pending export through the image file, rather than inserting a duplicate label.

## Actual Local Docker Process Topology

**Purpose:** Show local services, startup dependency, private storage and configured outbound calls.

**Editable complete DSL:** [deployment_architecture.eraserdiagram](eraser/deployment_architecture.eraserdiagram). Type: `cloud-architecture-diagram`.

**Source-code evidence:**

- `docker-compose.local.yml`
- `docker-compose.integrations.local.yml`
- `scripts/dev-up.sh`
- `Dockerfile`

**Architectural explanation:** The optional local frontend is Vite; the browser calls the API, rather than treating Vite as the production Nginx proxy. PostgreSQL/Redis have private networking and PostgreSQL/Beat have named persistence. Redis is ephemeral. Production Compose, protected promotion and managed service intentions are separate acceptance targets.

**Report placement:** Chapter 3, Section 3.10; discussed in Chapter 4.9.

**LaTeX integration after export:**

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.96\textwidth,height=0.68\textheight,keepaspectratio]{figures/architecture/deployment_architecture.pdf}
  \caption{Actual Local Docker Process Topology}
  \label{fig:deployment}
\end{figure}
```

Reference it with `Figure~\ref{fig:deployment}`. The main source already uses the matching figure macro and label; replace its pending export through the image file, rather than inserting a duplicate label.

## Actor-Capability View and Acceptance Gates

**Purpose:** Relate seller and platform authority to actual permitted workflows.

**Editable complete DSL:** [actor_capabilities.eraserdiagram](eraser/actor_capabilities.eraserdiagram). Type: `flow-chart`.

**Source-code evidence:**

- `src/marketing_ai/domain/identity/permissions.py`
- `src/marketing_ai/application/identity/authorization.py`
- `frontend/src/features/auth/route-access.ts`
- `frontend/src/features/proposals/workspace.ts`

**Architectural explanation:** This is a capability/interaction aid, not complete formal UML use-case notation. Seller scope applies to every actor. Platform global control requires both authorities. Orange workflows retain production acceptance gates.

**Report placement:** Chapter 2, Section 2.7.

**LaTeX integration after export:**

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.96\textwidth,height=0.68\textheight,keepaspectratio]{figures/architecture/actor_capabilities.pdf}
  \caption{Actor-Capability View and Acceptance Gates}
  \label{fig:actors}
\end{figure}
```

Reference it with `Figure~\ref{fig:actors}`. The main source already uses the matching figure macro and label; replace its pending export through the image file, rather than inserting a duplicate label.

## Assistant POST SSE and Durable Recovery

**Purpose:** Distinguish committed receipt, application asyncio execution and stream/recovery lifetime.

**Editable complete DSL:** [assistant_sequence.eraserdiagram](eraser/assistant_sequence.eraserdiagram). Type: `sequence-diagram`.

**Source-code evidence:**

- `src/marketing_ai/application/assistant/send_message.py`
- `src/marketing_ai/api/v1/assistant.py`
- `src/marketing_ai/application/assistant/router.py`
- `frontend/src/features/assistant/sse.ts`

**Architectural explanation:** New work starts only after reservation. A stream is transport rather than proof of business success. Parallel blocks distinguish task persistence from client observation; abort does not necessarily cancel committed work. Receipt replay never automatically redispatches a RUNNING task.

**Report placement:** Chapter 4, Section 4.6.

**LaTeX integration after export:**

```latex
\begin{figure}[htbp]
  \centering
  \includegraphics[width=0.96\textwidth,height=0.68\textheight,keepaspectratio]{figures/architecture/assistant_sequence.pdf}
  \caption{Assistant POST SSE and Durable Recovery}
  \label{fig:assistant}
\end{figure}
```

Reference it with `Figure~\ref{fig:assistant}`. The main source already uses the matching figure macro and label; replace its pending export through the image file, rather than inserting a duplicate label.

