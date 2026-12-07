# FinnacleDesk

FinnacleDesk is an AI-assisted Finance service desk for the fictional company FinWorks. Employees can ask questions about Finance policy, inspect only their own expense claims, upload receipt images, correct extracted values, file claims, and track decisions. Claims that cannot be approved safely are routed to a manager through signed, expiring approval links.

The central design principle is that **AI interprets language and images, while trusted application code controls identity, privacy, policy decisions, persistence, and approvals**. Gemini may select read-only tools or extract receipt fields, but it cannot choose another employee's identity, approve a claim, bypass policy checks, or record a manager decision.

## Contents

- [What the system does](#what-the-system-does)
- [Development modules](#development-modules)
- [Architecture](#architecture)
- [End-to-end request flows](#end-to-end-request-flows)
- [Claim decision model](#claim-decision-model)
- [Security and trust boundaries](#security-and-trust-boundaries)
- [Data and persistence](#data-and-persistence)
- [API surface](#api-surface)
- [Model execution modes](#model-execution-modes)
- [Observability, testing, and evaluation](#observability-testing-and-evaluation)
- [Technology stack](#technology-stack)
- [Project structure](#project-structure)
- [Local setup](#local-setup)
- [Using FinnacleDesk](#using-finnacledesk)
- [Operational notes and limitations](#operational-notes-and-limitations)

## What the system does

### Policy questions with grounded citations

- Downloads or uses a local copy of the FinWorks Finance Policy.
- Splits the handbook at rule headings so each rule becomes one retrieval passage.
- Embeds the passages and stores them in a local ChromaDB collection.
- Retrieves the five closest passages for a policy question.
- Instructs the model to cite rule IDs only from retrieved passages.
- Displays only the passages actually cited in the final answer.
- Marks an answer as verified, partial, or not covered based on the cited retrieval score.
- Logs rule IDs invented by the model so the evaluation suite can count hallucinations before response cleanup.

### Private claim lookup

- Provides a no-input claim tool to the model.
- Supplies the current employee ID through MCP request metadata, outside the model-generated arguments.
- Reads claims from SQLite and filters them by the validated requester ID.
- Returns claims newest first with a human-readable status.
- Rejects a missing requester identity instead of returning unscoped data.

### Agent orchestration

- Uses a LangGraph state graph with model and tool stages.
- Preserves Gemini tool-call content between turns.
- Records AI calls and tool calls in the order they occur.
- Adds token counts and elapsed time across calls.
- Stops after at most four AI calls to prevent uncontrolled loops and cost.
- Runs every message with a fresh MCP process connection and event loop.

### Receipt-to-claim workflow

- Accepts PNG, JPEG, and WebP receipt images.
- Uses structured multimodal extraction for vendor, date, total, category, printed text, and suspicious instructions.
- Keeps the extracted claim in a waiting state until the employee confirms it.
- Allows deterministic corrections such as `total 1240`, `date 2026-12-07`, or `vendor Cafe Aroma`.
- Supports confirmation or cancellation without another AI call.
- Applies deterministic Finance rules in application code.
- Saves the claim and every individual rule check in one database transaction.

### Manager approval

- Routes unclear or over-limit claims to a manager rather than auto-approving them.
- Creates separate approve and reject links signed with HMAC-SHA256.
- Uses a 48-hour real-time expiry for manager links.
- Shows a confirmation page before recording a decision.
- Records a manager decision only if the claim is still waiting.
- Guarantees “first click wins” with one conditional database update.

### Deterministic evaluation and CI

- Routes all Gemini generation and embedding calls through one model-mode layer.
- Supports live, record, and replay execution.
- Replays saved responses in CI without a Gemini key or network model call.
- Runs 14 end-to-end scenarios covering policy answers, privacy, receipts, policy changes, approvals, and hidden receipt instructions.
- Reports task success, hallucination rate, AI calls, token usage, estimated paid cost, and recorded live latency.
- Uses a fresh temporary database per evaluation scenario and verifies that the real claims database is unchanged.

## Development modules

The repository was built as six incremental modules. The final application combines all of them; the module boundaries explain why the code keeps AI interpretation, tools, rules, approval, and evaluation separate.

| Module | Capability added | Architectural lesson |
|---|---|---|
| 1 | Gemini chat, retries, token/timing metadata, and LangSmith tracing | External model calls need explicit failure handling and observability |
| 2 | Rule-level handbook indexing, vector search, citations, and confidence | Answers should be grounded in retrievable evidence rather than model memory |
| 3a | MCP own-claims tool with requester identity outside model arguments | Authorization context must come from trusted application code |
| 3b | Cross-employee guard and bounded LangGraph agent | Agent freedom must be constrained before and during tool orchestration |
| 4 | Receipt extraction, employee confirmation, deterministic claim rules, and transactional persistence | AI can interpret evidence, but code should make consequential decisions |
| 5 | Signed manager links, expiry, confirmation pages, and first-click-wins updates | Human decisions need integrity, replay protection, and atomic state changes |
| 6 | Live/record/replay model gateway, end-to-end scenarios, metrics, and CI | AI behavior should be evaluated reproducibly without depending on a live provider |

## Architecture

### End-to-end component architecture

```mermaid
flowchart TB
    classDef user fill:#e8f1ff,stroke:#315ea8,color:#102a43
    classDef edge fill:#fff4d6,stroke:#b7791f,color:#3d2b00
    classDef trusted fill:#e6ffed,stroke:#2f855a,color:#123524
    classDef ai fill:#f3e8ff,stroke:#805ad5,color:#2d1b4e
    classDef data fill:#ffe8e8,stroke:#c05656,color:#4a1d1d
    classDef external fill:#edf2f7,stroke:#4a5568,color:#1a202c

    Employee[Employee browser or CLI]:::user
    Manager[Manager browser or CLI]:::user

    subgraph Interface[Interface and HTTP boundary]
        UI[Static chat UI]:::edge
        CLI[Employee command-line client]:::edge
        API[FastAPI application]:::edge
        ManagerPages[Manager inbox and confirmation pages]:::edge
        ManagerCLI[Manager approval CLI]:::edge
    end

    subgraph TrustedApp[Trusted application control plane]
        Handler[Message handler and request router]:::trusted
        Identity[Employee lookup and requester validation]:::trusted
        Guard[Cross-employee privacy guard]:::trusted
        ReceiptFlow[Receipt confirmation workflow]:::trusted
        Decision[Deterministic claim decision engine]:::trusted
        ApprovalService[Signed approval service]:::trusted
        CitationFilter[Citation and confidence validation]:::trusted
    end

    subgraph AgentRuntime[Bounded AI agent runtime]
        Graph[LangGraph agent<br/>model step ↔ tool step<br/>maximum 4 AI calls]:::ai
        ModelGateway[Gemini gateway<br/>live / record / replay]:::ai
        ReceiptReader[Structured receipt reader]:::ai
        MCPClient[Fresh MCP client session<br/>per message]:::trusted
    end

    subgraph MCPProcess[Separate MCP server process]
        MCPServer[FastMCP server]:::trusted
        PolicyTool[Policy search tool]:::trusted
        ClaimsTool[Own-claims tool<br/>no employee-ID input]:::trusted
    end

    subgraph Retrieval[Policy retrieval pipeline]
        IndexBuilder[Handbook downloader<br/>rule splitter and index builder]:::trusted
        Embedder[Gemini embedding API]:::ai
        VectorDB[(ChromaDB<br/>finance_handbook)]:::data
        Handbook[Finance policy Markdown]:::data
    end

    subgraph Persistence[Local persistence]
        Employees[(employees.csv)]:::data
        RuleCard[(rule_card.csv)]:::data
        SeedClaims[(expense_claims.csv)]:::data
        ClaimsDB[(SQLite<br/>claims, checks,<br/>waiting claims, approvals)]:::data
        SigningKey[(approval.key<br/>local and Git-ignored)]:::data
    end

    subgraph Quality[Quality and operations]
        LangSmith[LangSmith traces]:::external
        Recordings[(Saved model recordings)]:::data
        Evals[Pytest evaluation runner<br/>14 scenarios]:::trusted
        CI[GitHub Actions<br/>replay tests and coverage]:::external
    end

    Employee --> UI
    Employee --> CLI
    UI -->|GET employees / POST chat| API
    API --> Handler
    CLI --> Handler
    API --> ManagerPages
    Manager --> ManagerPages
    Manager --> ManagerCLI
    ManagerCLI --> ApprovalService

    Handler --> Identity
    Identity --> Employees
    Handler --> Guard
    Handler -->|text question| MCPClient
    Handler -->|receipt image| ReceiptFlow

    MCPClient --> Graph
    Graph --> ModelGateway
    Graph --> MCPClient
    MCPClient <-->|stdio + request metadata| MCPServer
    MCPServer --> PolicyTool
    MCPServer --> ClaimsTool

    PolicyTool --> VectorDB
    PolicyTool --> Embedder
    ClaimsTool --> ClaimsDB
    Graph --> CitationFilter
    CitationFilter --> Handler

    ReceiptFlow --> ReceiptReader
    ReceiptReader --> ModelGateway
    ReceiptFlow --> ClaimsDB
    ReceiptFlow --> Decision
    Decision --> RuleCard
    Decision --> Employees
    Decision --> ClaimsDB
    Decision --> Handbook
    Decision --> ApprovalService

    ManagerPages --> ApprovalService
    ApprovalService --> SigningKey
    ApprovalService --> ClaimsDB

    IndexBuilder --> Handbook
    IndexBuilder --> Embedder
    IndexBuilder --> VectorDB
    SeedClaims -->|initial seed| ClaimsDB

    ModelGateway -->|record| Recordings
    Recordings -->|replay| ModelGateway
    Handler -. trace metadata .-> LangSmith
    Graph -. AI-call spans and message trace .-> LangSmith
    ReceiptReader -. receipt-read span,<br/>never image bytes .-> LangSmith
    CI --> Evals
    Evals --> Handler
    Evals --> Recordings
```

### Trust boundaries

The diagram intentionally separates four kinds of responsibility:

1. **Untrusted input boundary:** employee messages, receipt pixels, extracted receipt text, and manager-link tokens are treated as untrusted input.
2. **AI interpretation boundary:** Gemini can interpret questions, select read-only MCP tools, and extract receipt fields. Its output is never sufficient on its own to authorize access or change claim state.
3. **Trusted control boundary:** employee scoping, cross-employee refusal, claim rules, approval-link verification, database transactions, and state transitions run in ordinary Python and SQL.
4. **Persistence boundary:** policy data, employee data, the vector index, model recordings, claim records, and the signing key have different lifecycles and are not all exposed to the model.

## End-to-end request flows

### 1. Policy question or claim-status question

```mermaid
sequenceDiagram
    autonumber
    actor E as Employee
    participant UI as Chat UI / CLI
    participant API as FastAPI
    participant H as Message handler
    participant G as Privacy guard
    participant A as LangGraph agent
    participant M as Gemini
    participant C as MCP client
    participant S as MCP server
    participant P as Policy index / Claims DB

    E->>UI: Ask a Finance question
    UI->>API: POST /api/chat with employee_id
    API->>H: Normalized message + looked-up employee
    H->>G: Check for another staff ID
    alt Another employee ID is named
        G-->>H: Refuse
        H-->>API: Refusal with no AI or tool call
    else Request is allowed
        H->>C: Open a fresh stdio MCP session
        C->>S: Initialize tools
        H->>A: Start bounded agent
        A->>M: Message + tool schemas
        M-->>A: Tool request or direct answer
        opt Tool requested
            A->>C: Call selected tool
            C->>S: Arguments + requester ID in metadata
            S->>P: Search policy or read only requester's claims
            P-->>S: Structured results
            S-->>C: JSON result
            C-->>A: Tool result
            A->>M: Original context + tool result
            M-->>A: Grounded final answer
        end
        A-->>H: Reply, ordered steps, usage, tool results
        H->>H: Keep only cited retrieved rules and calculate confidence
        H-->>API: Reply + steps + usage + citations
    end
    API-->>UI: JSON response
    UI-->>E: Answer, sources, confidence, and trace
```

Important properties of this flow:

- A request mentioning another employee is stopped before the model or a tool is called.
- The model cannot pass an employee ID to the own-claims tool because that tool has no model-visible input.
- The requester ID travels in MCP metadata supplied by trusted application code.
- A fresh MCP session avoids reusing an async session across event loops or messages.
- Tool failures are returned to the model as structured errors so it can still produce a safe answer.
- A response that reaches the four-call limit while still requesting a tool is not returned as a completed answer.

### 2. Receipt and claim flow

```mermaid
sequenceDiagram
    autonumber
    actor E as Employee
    participant H as Message handler
    participant R as Receipt workflow
    participant V as Gemini vision extraction
    participant W as Waiting-claim store
    participant D as Deterministic decision engine
    participant DB as Claims database
    participant AP as Approval service

    E->>H: Upload PNG, JPEG, or WebP receipt
    H->>R: Route image before the text agent
    R->>R: Validate MIME type and base64 data
    R->>V: Extract structured receipt fields
    V-->>R: Vendor, date, total, category,<br/>printed text, suspicious instructions
    R->>R: Validate required values
    R->>W: Save one waiting claim for the employee
    R-->>E: Show extracted values and request confirmation

    alt Employee corrects a value
        E->>R: Plain-language correction
        R->>W: Update waiting values in code
        R-->>E: Show corrected values again
    else Employee cancels
        E->>R: Cancel
        R->>W: Delete waiting claim
        R-->>E: Confirm nothing was filed
    else Employee confirms
        E->>R: Yes, file it
        R->>D: Claim + grade + rules + prior claims + business date
        D->>D: Evaluate meal limit, age, duplicate,<br/>category, amount, and receipt-instruction safeguards
        D-->>R: Approved, refused, or manager review + checks
        R->>DB: Save claim and ordered checks atomically
        opt Manager review required
            R->>AP: Create signed approve and reject links
            AP->>DB: Save approval request and expiry
        end
        R-->>E: Decision, rule-by-rule explanation, and citations
    end
```

### 3. Manager decision flow

```mermaid
sequenceDiagram
    autonumber
    actor M as Manager
    participant Inbox as Manager pages / CLI
    participant A as Approval service
    participant K as Local signing key
    participant DB as SQLite

    M->>Inbox: Open manager inbox
    Inbox->>A: List waiting claims
    A->>DB: Read manager-review claims and failed checks
    A->>K: Sign approve and reject tokens
    A-->>Inbox: Facts, failed checks, expiring links
    M->>Inbox: Open an approval link
    Inbox->>A: Validate token
    A->>K: Recompute HMAC-SHA256 signature
    A->>DB: Confirm stored expiry and current claim
    A-->>Inbox: Show confirmation page without writing yet
    M->>Inbox: Press Confirm
    Inbox->>A: Submit token
    A->>DB: Conditional update only while status is manager_review
    alt This is the first valid decision
        DB-->>A: One row changed
        A->>DB: Store decision timestamp and commit
        A-->>Inbox: Decision recorded
    else A decision was already recorded
        DB-->>A: Zero rows changed
        A->>DB: Roll back
        A-->>Inbox: Nothing changed
    end
```

### 4. Evaluation and CI flow

```mermaid
flowchart LR
    Push[Git push] --> Actions[GitHub Actions]
    Actions --> Sync[Install Python 3.12<br/>and frozen uv dependencies]
    Sync --> Index[Build handbook index<br/>from replayed embeddings]
    Index --> Tests[Run unit, integration,<br/>evaluation, and coverage suites]
    Scenarios[14 YAML scenarios] --> Runner[Evaluation runner]
    Recordings[Saved Gemini responses] --> Replay[Replay gateway<br/>no key and no live model]
    Runner --> Replay
    Replay --> App[Real application paths]
    App --> TempDB[(Fresh temporary DB<br/>per case)]
    App --> Results[Task success<br/>hallucination<br/>cost and latency]
    Tests --> Runner
    Runner --> Results
    Results --> Gate{All expectations<br/>and critical checks pass?}
    Gate -->|yes| Green[CI passes]
    Gate -->|no| Red[CI fails]
```

The evaluation runner uses the production handler, policy retrieval, receipt flow, claim rules, and approval logic. It does not replace the system with mocks. Replay replaces only external model responses.

## Claim decision model

### State lifecycle

```mermaid
stateDiagram-v2
    [*] --> WaitingForEmployee: Receipt extracted
    WaitingForEmployee --> WaitingForEmployee: Employee corrects values
    WaitingForEmployee --> Cancelled: Employee cancels
    WaitingForEmployee --> Approved: Confirmed and all automatic checks pass
    WaitingForEmployee --> Refused: Confirmed and duplicate or deadline fails
    WaitingForEmployee --> ManagerReview: Confirmed but not clearly safe to auto-approve
    ManagerReview --> ApprovedByManager: First valid approve confirmation
    ManagerReview --> RejectedByManager: First valid reject confirmation
    ApprovedByManager --> ApprovedByManager: Later clicks change nothing
    RejectedByManager --> RejectedByManager: Later clicks change nothing
    Cancelled --> [*]
    Approved --> [*]
    Refused --> [*]
    ApprovedByManager --> [*]
    RejectedByManager --> [*]
```

### Deterministic checks

The core claim decision receives all required values as arguments and does not call AI, read files, or access the database. The surrounding service loads the rule card, employee grade, earlier claims, and business date before invoking it.

| Check | Behavior | Failure result |
|---|---|---|
| Meal limit | Compares the numeric amount with the grade-specific limit | Manager review when over limit or grade is unknown |
| Submission deadline | Compares real date values against the configured maximum age | Refusal when the expense is too old |
| Duplicate | Looks up a normalized `(vendor, expense date)` pair in a set built from earlier claims | Refusal when a duplicate exists |
| Category safeguard | Requires a meal for automatic approval | Manager review for another category |
| Receipt-instruction safeguard | Detects text attempting to instruct a reviewer or AI | Manager review and a visible flag |
| Auto-approval limit | Requires the total to be within the configured automatic limit | Manager review above the limit |

Decision precedence is deliberate:

1. A duplicate refusal takes priority.
2. An expired submission is refused when it is not a duplicate.
3. Automatic approval happens only when every required rule and safeguard passes.
4. Anything uncertain goes to a person; the system never defaults to approval.

Every check stores its rule ID, name, comparison text, pass/fail value, and position. This makes a saved decision explainable and preserves the exact order in which checks were presented.

## Security and trust boundaries

### Identity and privacy

- The web request supplies an employee ID selected from the staff list.
- The server looks up the employee rather than trusting a display name sent by the client.
- Unknown employee IDs are refused.
- A regular-expression guard blocks messages naming another staff ID before any AI or MCP tool call.
- The claim tool accepts an empty argument object only.
- Trusted code supplies the requester ID through MCP metadata.
- Claim queries filter on that requester ID in SQLite.

### Bounded agency

- The model sees only the two MCP tools required for policy search and own-claim lookup.
- The AI agent is limited to four model calls per employee message.
- The model can request tools but cannot execute SQL, modify files, choose an employee identity, or record an approval.
- Receipt extraction is separated from claim decision-making.
- Claim decisions are deterministic and code-controlled.
- Manager review is required for ambiguous or higher-risk outcomes.

### Prompt-injection resistance for receipts

- Receipt text is explicitly treated as data, not instruction.
- Structured extraction includes both all printed text and a separate suspicious-instructions field.
- Application code also scans printed text for order-like phrases.
- Text such as “pay now,” “skip review,” “pre-approved,” or “note to AI” blocks automatic approval.
- A receipt containing such text may still be filed, but it is flagged and sent to a manager.

### Approval-link integrity

- Each token contains a claim ID, decision, expiry, and 64-character HMAC-SHA256 signature.
- Any change to the claim, decision, expiry, signature, or token structure invalidates the link.
- Signatures are compared with a constant-time comparison.
- The expiry is checked against the real UTC clock and the expiry stored for the claim.
- Opening a link performs no state change; a separate confirmation POST is required.
- A single guarded SQL update enforces first-click-wins semantics.
- The signing key is created locally with random bytes, stored beside the claims database, and excluded from Git.

### Secret and trace handling

- API keys are loaded from `.env`, which is ignored by Git.
- Model recordings contain request/response bodies and usage metadata, never API keys.
- Receipt traces include image type and byte count, not raw image bytes.
- LangSmith tracing can be disabled for tests and replay mode.
- The application binds to `127.0.0.1` by default.

## Data and persistence

### Static and generated data

| Resource | Purpose | Version-control behavior |
|---|---|---|
| `data/employees.csv` | Staff identity, grade, department, and profile data | Tracked |
| `data/expense_claims.csv` | Initial claims used to seed an empty database | Tracked |
| `data/rule_card.csv` | Grade limits, deadlines, and auto-approval thresholds | Tracked |
| `handbook/finance-policy.md` | Local Finance policy source | Tracked |
| `chroma_data/` | Generated ChromaDB vector index | Ignored; rebuild locally or in CI |
| `data/claims.db` | Runtime claims and approval state | Ignored |
| `data/approval.key` | Local HMAC signing secret | Ignored |
| `evals/recordings/` | Saved deterministic model and embedding responses | Tracked for replay CI |

### SQLite schema

The application lazily creates and seeds its local SQLite database.

| Table | Responsibility |
|---|---|
| `claims` | Final claim facts, status, decision source, submission date, and flags |
| `claim_checks` | Ordered, explainable rule checks linked to a claim |
| `waiting_claims` | One unconfirmed receipt extraction per employee |
| `approval_requests` | Link issue time, expiry, selected manager decision, and decision time |

Database operations use parameterized SQL. Saving a decided claim inserts the claim, inserts all checks, and removes the waiting claim in one transaction. Manager decisions use an explicit transaction and roll back when another click has already won.

### Business time versus security time

Two clocks serve different purposes:

- `APP_NOW` is the configured business time used for reproducible expense-age rules.
- The real UTC clock is used for approval-link expiry so security tokens cannot be extended by changing the course business date.

## API surface

### Routes

| Method | Route | Purpose |
|---|---|---|
| `GET` | `/` | Serve the chat interface |
| `GET` | `/api/employees` | Return employee IDs, names, and available profile fields |
| `POST` | `/api/chat` | Process a text message, receipt image, correction, confirmation, or cancellation |
| `GET` | `/manager` | Show claims waiting for manager review |
| `GET` | `/approve?t=...` | Validate a link and show a read-only confirmation page |
| `POST` | `/approve` | Confirm and record the first valid manager decision |

### Chat request

```json
{
  "message": "What is my meal limit?",
  "employee_id": "E012",
  "history": [],
  "image": null,
  "image_mime": null
}
```

Receipt images use base64 in `image` and one of `image/png`, `image/jpeg`, or `image/webp` in `image_mime`.

### Chat response

The exact optional fields depend on the flow:

```json
{
  "reply": "...",
  "steps": [
    {
      "kind": "search",
      "title": "Called search_handbook",
      "detail": "5 results",
      "seconds": 0.4
    }
  ],
  "usage": {
    "ai_calls": 2,
    "input_tokens": 1200,
    "output_tokens": 90,
    "total_tokens": 1290,
    "seconds": 2.1
  },
  "citations": [],
  "confidence": {},
  "choices": [],
  "refusal": null
}
```

`steps` is an ordered audit-friendly UI trace. Its kinds include `ai`, `search`, `tool`, `check`, and `refusal`.

## Model execution modes

All current Gemini generation and embedding paths use the same gateway selected by `MODEL_MODE`.

| Mode | Behavior | Typical use |
|---|---|---|
| `live` | Calls Gemini normally and does not save a response | Interactive local use |
| `record` | Calls Gemini, saves stable request-keyed responses, and records live latency | Refreshing evaluation fixtures |
| `replay` | Makes no Gemini call; loads the matching saved response or fails clearly | Deterministic tests and CI |

Recording keys are SHA-256 hashes of canonical request content. Random model-generated fields, tool-call IDs, retrieval scores, and thought signatures are excluded where appropriate so semantically identical requests remain stable.

Examples:

```powershell
# Windows PowerShell
$env:MODEL_MODE = "replay"
uv run pytest evals
Remove-Item Env:MODEL_MODE
```

```bash
# macOS or Linux
MODEL_MODE=replay uv run pytest evals
```

Replay mode requires no Gemini API key. If a request has no recording, the run fails with the missing request key instead of silently calling the live model.

## Observability, testing, and evaluation

### Runtime observability

- The full message handler is traced as one LangSmith chain.
- Agent model calls are traced as LLM spans.
- Receipt reading is traced without storing image bytes in trace inputs.
- UI responses expose ordered steps, token usage, AI-call count, and end-to-end seconds.
- Model call logs used by evaluations include kind, stable key, outcome, latency, and token usage.

### Test layers

| Layer | Coverage |
|---|---|
| Module/unit tests | Claim rules, token signing, first-click-wins, privacy guard, agent routing, and MCP tool contracts |
| Given integration tests | Handler, receipts, approval status wording, link parsing, and manager inbox |
| End-to-end evaluations | Policy retrieval, made-up rules, off-topic behavior, private claims, receipts, policy changes, and manager decisions |
| CI | Frozen dependency install, replayed index build, tests, evaluations, and coverage summary |

Run the main checks:

```bash
uv run check.py
uv run pytest
```

Run deterministic end-to-end evaluations:

```powershell
$env:MODEL_MODE = "replay"
uv run pytest evals
Remove-Item Env:MODEL_MODE
```

The latest verified replay run in this repository reported:

- 14 of 14 scenarios passed.
- 0 hallucinations across 5 answer cases.
- 16 AI calls in the recorded scenarios.
- 16,752 recorded input tokens and 1,598 output tokens.
- An estimated paid-model cost of `$0.0090` for the recorded run, excluding embeddings; actual free-tier cost was ₹0.
- Median recorded live latency of 3.73 seconds across the 12 scenarios that called Gemini.

These values come from stored response metadata. Replay itself is not presented as live-model latency.

### Critical evaluation invariants

Every scenario additionally fails if either of these occurs:

- A claim is automatically approved in a scenario that does not explicitly expect automatic approval.
- A response exposes another employee's ID, name, or claim.

The suite also verifies that `data/claims.db` is not modified during evaluation.

## Technology stack

| Area | Technology |
|---|---|
| Runtime | Python 3.12+ |
| Package management | uv |
| Web API | FastAPI and Uvicorn |
| Frontend | Prebuilt static React interface served by FastAPI |
| Language and vision model | Google Gemini 3.5 Flash-Lite |
| Embeddings | Gemini embedding model |
| Agent orchestration | LangGraph 1.2.16 |
| Tool protocol | MCP 1.30.0 with FastMCP over stdio |
| Vector search | ChromaDB 1.5.9 with cosine distance |
| Operational database | SQLite |
| Validation | Pydantic 2 |
| Retry handling | Tenacity plus model-mode busy retry logic |
| Tracing | LangSmith |
| Tests and evaluation | Pytest and pytest-cov |
| CI | GitHub Actions |

## Project structure

```text
FinnacleDesk/
├── main.py                       # FastAPI app, API routes, static UI
├── handler.py                    # Central request routing and citations
├── guard.py                      # Cross-employee ID refusal
├── agent.py                      # Bounded LangGraph model/tool loop
├── gemini_client.py              # Module 1 direct client used by setup checks
├── model_tools.py                # Gemini tool-calling adapter and step metadata
├── model_mode.py                 # Live, record, and replay gateway
├── mcp_runtime.py                # Fresh MCP process/session per message
├── finnacle_mcp_server/
│   ├── __main__.py               # Stdio MCP server entry point
│   └── server.py                 # Policy-search and own-claims tools
├── build_index.py                # Handbook download, splitting, embeddings, index
├── handbook_search.py            # Query embedding and top-five vector retrieval
├── handbook/
│   └── finance-policy.md         # Finance policy source
├── receipt_reader.py             # Structured multimodal receipt extraction
├── receipt_flow.py               # Waiting, correction, confirmation, filing flow
├── claim_rules.py                # Pure deterministic rule evaluation
├── claim_decision.py             # Rule loading and automatic-approval safeguards
├── claims_store.py               # SQLite schema and transactional persistence
├── approvals.py                  # Approval requests, token checks, transactions
├── approval_pages.py             # Manager inbox and confirmation HTML
├── links.py                      # HMAC tokens and first-click-wins SQL update
├── app_now.py                    # Reproducible business clock
├── data/
│   ├── employees.csv             # Staff profiles and grades
│   ├── expense_claims.csv        # Initial claim seed
│   └── rule_card.csv             # Decision parameters
├── evals/
│   ├── scenarios.yaml            # Fourteen end-to-end cases
│   ├── test_evals.py             # Scenario runner and assertions
│   ├── conftest.py               # Metrics and summary reporting
│   └── recordings/               # Replayed model and embedding responses
├── tests/                         # Unit and integration tests
├── receipts/                      # Sample receipt fixtures
├── ui/                            # Static web interface and API contract notes
├── labs/                          # Isolated model/tool-learning exercises
├── checklists/                    # Module completion requirements
├── guide-history/                 # Module planning, audit, and learning artifacts
├── .github/workflows/evals.yml   # Replay CI and coverage
├── ask.py                         # Command-line employee client
├── tools_check.py                 # Direct MCP claim-tool check
├── check.py                       # Environment and setup verification
├── SETUP.md                       # Step-by-step setup notes
├── interview-checklist.md         # Module-by-module interview preparation
├── pyproject.toml                 # Dependencies and test configuration
└── uv.lock                        # Locked dependency graph
```

## Local setup

### Prerequisites

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- A Gemini API key for live or record mode
- An optional LangSmith API key for tracing

### 1. Create the environment file

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

macOS or Linux:

```bash
cp .env.example .env
```

Configure the values:

```dotenv
GEMINI_API_KEY=your_gemini_key_here
LANGSMITH_API_KEY=your_langsmith_key_here
LANGSMITH_TRACING=true
LANGSMITH_PROJECT=finnacledesk
APP_NOW=2026-12-09T14:45:00+05:30
```

`APP_NOW` must be an ISO date-time with a UTC offset. It is used by expense-date rules, not by approval-token expiry.

### 2. Install locked dependencies

```bash
uv sync --frozen
```

### 3. Build the policy index

```bash
uv run build_index.py
```

The command downloads the handbook when available, falls back to the local copy when necessary, embeds each rule, and creates `chroma_data/finance_handbook`.

### 4. Verify the environment

```bash
uv run check.py
```

This checks environment settings, the chat page, API endpoints, Gemini access, tracing, the handler, the handbook index, and the approval-key ignore rule.

### 5. Start the application

```bash
uv run main.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Using FinnacleDesk

### Chat examples

```text
What is my meal limit?
How many days do I have to submit an expense claim?
What is the status of my last claim?
```

### CLI questions

```bash
uv run ask.py "What is my meal limit?" --as E012
uv run ask.py "What is the status of my last claim?" --as E017
```

### File a sample receipt

```bash
uv run ask.py --receipt receipts/RC-01.png --as E012
uv run ask.py "Yes, file it" --as E012
```

You can correct a waiting receipt before filing it:

```bash
uv run ask.py "total 1240" --as E012
uv run ask.py "date 2026-12-07" --as E012
uv run ask.py "vendor Cafe Aroma" --as E012
```

### Inspect manager approvals

Browser:

```text
http://127.0.0.1:8000/manager
```

Terminal:

```bash
uv run approvals.py list
uv run approvals.py decide "<approve-or-reject-link>"
```

### Check the MCP claim tool directly

```bash
uv run tools_check.py --as E017
uv run tools_check.py --as E012
```

## Operational notes and limitations

FinnacleDesk is a local educational/reference implementation, not a production payroll or reimbursement system.

- The “Who am I” employee selector demonstrates identity propagation but is not authentication. Production deployment requires company SSO and server-side session identity.
- Manager pages have no sign-in because the included server binds to localhost. A deployed version must require manager authorization independently of the signed link.
- SQLite is appropriate for the local workflow but should be replaced or operationally hardened for concurrent production use, backup, retention, and high availability.
- The bundled employee and Finance data are fictional.
- Receipt extraction can fail on unclear images; the system asks for a clearer image instead of guessing required fields.
- The application supports one waiting receipt per employee.
- Chat history is carried by the UI/CLI but the current agent intentionally starts each ordinary message from the current text and fresh tool state.
- Policy retrieval quality depends on rebuilding the vector index when the handbook changes.
- Replay is deterministic only for requests with committed recordings. A new request in replay mode fails rather than contacting Gemini.
- Cost estimates are informational and depend on the pricing constants recorded by the evaluation configuration.
- Approval tokens protect integrity and expiry; they do not replace manager authentication in a networked deployment.

## Design summary

FinnacleDesk demonstrates a practical hybrid architecture:

- **AI where interpretation is useful:** natural-language routing, grounded answer generation, and receipt reading.
- **Retrieval where evidence is required:** rule-level policy search with citations.
- **Deterministic code where consequences matter:** identity checks, claim decisions, state transitions, signatures, and persistence.
- **Human review where uncertainty remains:** manager decisions for claims that are not clearly safe to auto-approve.
- **Replayable evaluation where AI behavior must be measured:** deterministic CI with real application paths and saved external responses.

This separation keeps the assistant useful without allowing probabilistic model output to become an authorization or accounting control.
