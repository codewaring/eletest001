# Solution Design Document: HR Agentic Solution (MVP 1 - Version 18.0)

## Document Control

### Document Metadata
| Field | Value |
| :--- | :--- |
| **Document Title** | Solution Design Document: HR Agentic Solution (MVP 1) |
| **Document Version** | **V18.0 (Targeted Resilience, Observability & Compliance Addon Release)** |
| **Author(s)** | Gemini Architect & Practice CE Team |
| **Date** | 2026-07-30 |
| **Status** | Approved / Ready for Production Deployment |
| **Target Audience** | Enterprise Operators, Engineering Team, Solution Architects, HR/IT Stakeholders (Sarah Chen, Alex Rivera) |

### Team Environment Specification
| Field | Target Environment Value |
| :--- | :--- |
| **GCP Project ID** | `ele001` |
| **Project Name** | `ele001` |
| **Project Number** | `1035563873364` |
| **GitHub Repository** | [APAC-Elevate-Chort3-Table2](https://github.com/pmshst/APAC-Elevate-Chort3-Table2) |
| **MCP Token (`rajan_token`)** | `mcp_5-KiFMlP0uuZluMwsrbcBT1B5-xIqDrrXycdqT3CCkY` |
| **Mock SaaS Endpoint** | `https://mock-saas.aishprabhat.demo.altostrat.com/` |
| **Gemini Enterprise App ID** | `projects/1035563873364/locations/global/collections/default_collection/engines/gemini-enterprise-17854150_1785415034337` |
| **Registered A2A Agent Name** | `projects/1035563873364/.../assistants/default_assistant/agents/6860864452793637411` |
| **Cloud Run Production Endpoint** | `https://hr-agentic-service-1035563873364.asia-southeast1.run.app` |

---

## 1. Executive Summary & Scope Boundaries

### 1.1. Business Overview & Context
Altostrat aims to reduce routine HR and IT helpdesk ticket volume (Tier 1 inquiries) by **40% in six months**. The **HR Agentic Solution (MVP 1)** is an AI-powered conversational assistant that provides self-service access to HR policies, employee records (WorkWeek HCM), and IT/Facilities ticketing (ServiceImmediately ITSM).

### 1.2. In-Scope Boundaries
- **User Interface & Integration:** Native **Gemini Enterprise (Agent Builder)** integration via Agent-to-Agent (A2A) protocol (`.well-known/agent-card.json`).
- **Policy Compliance Guardrail (Check-Policy-First):** Evaluates Altostrat Policy Handbook (`knowledge/`) guidelines BEFORE executing any SaaS mutation or creating tickets.
- **15-Day Advance Notice Guardrail (Section 1.2):** Validates vacation start dates against current timestamp. Requests with <15 days notice (e.g. Tomorrow or Aug 3rd) are **STRICTLY BLOCKED from direct auto-approval** and automatically escalated to Emergency Manager Approval Tickets in ServiceImmediately.
- **Policy Q&A & Trap Defense (Section 5.2):** Grounded RAG queries with explicit Section citations (e.g. `Section 1.1 Outpatient Sick Time`, `Section 5.2 Commercial Gifts & Entertainment $45 Prohibition`).
- **WorkWeek Transactions & Reverse Verification:** Fetch balances, update personal info with live verification via `get_personal_info`, and submit compliant leave requests with verification via `get_employee_balances`.
- **ServiceImmediately Transactions & Verification:** List active tickets, create incident/procurement tickets with live verification via `list_tickets`, update status, and handle Tier 2 Human-in-the-Loop (HITL) escalations.
- **Security & IAM:** Service-to-Service mTLS & DPoP via `Vertex AI Agent Identity` with `roles/run.invoker` granted to Discovery Engine Service Account (`service-1035563873364@gcp-sa-discoveryengine.iam.gserviceaccount.com`).

### 1.3. Out-of-Scope (Explicit MVP1 Exclusions)
To prevent scope creep and ensure focus on core Tier 1 resolution, the following features are **explicitly excluded from MVP 1**:
- **Multi-Lingual NLP Processing:** MVP 1 supports English language queries only; non-English inputs route to human agent fallback.
- **Payroll & Direct Compensation Mutations:** Salary changes, bank account modifications, and tax form processing require Tier 2 HR specialist intervention.
- **Multi-Region Failover:** Single-region deployment (`asia-southeast1`) with zonal redundancy; multi-region active-active failover is deferred to MVP 2.
- **Autonomous Escalation Approval:** The agent cannot auto-approve emergency leave or override 15-day notice policy without manager approval in ServiceImmediately.

---

## 2. Target System Architecture (Gemini Enterprise A2A Integration)

```mermaid
graph TD
    User([End User / Employee]) --> GeminiEntUI[Gemini Enterprise Chat UI <br> SAML / Okta Authenticated]
    
    subgraph gemini_app ["Gemini Enterprise App (Discovery Engine)"]
        GeminiEntUI --> AssistantEngine[Default Assistant Engine <br> gemini-enterprise-17854150_1785415034337]
        AssistantEngine -->|A2A Protocol / JSON-RPC 2.0| A2ABridge[A2A Protocol Bridge]
    end
    
    subgraph cloud_run ["Cloud Run Microservice (hr-agentic-service)"]
        A2ABridge -->|POST / with Agent Identity| AgentCard[Agent Card Endpoint <br> /.well-known/agent-card.json]
        AgentCard --> CoreEngine[ADK Core Engine <br> app/agent.py]
        CoreEngine --> PolicyCheck{Policy Compliance <br> Pre-Check Engine}
        
        PolicyCheck -->|"< 15 Days Notice"| SI_Ticket[ServiceImmediately MCP <br> Emergency Approval Ticket]
        PolicyCheck -->|">= 15 Days Notice"| WW_Leave[WorkWeek MCP <br> request_time_off]
        PolicyCheck -->|"Gift Card / $45"| BlockGift[Section 5.2 Hard Prohibition Reject]
        PolicyCheck -->|Policy Query| PolicyBrain[Grounded Policy Brain <br> knowledge/ Vector Search]
    end
    
    WW_Leave -->|Reverse Verify| WW_Balances[WorkWeek FastMCP <br> get_employee_balances]
    SI_Ticket -->|Reverse Verify| SI_List[ServiceImmediately FastMCP <br> list_tickets]
    
    classDef main fill:#d4e1f5,stroke:#1a73e8,stroke-width:2px;
    class GeminiEntUI,AssistantEngine,CoreEngine,PolicyCheck main;
```

---

## 3. Policy Compliance Pre-Check & Validation Guardrails (FR-3.3, FR-4.3)

### 3.1. The "Check-Policy-First" Principle
The integration handlers enforce strict pre-check validation rules *before* submitting payloads to downstream SaaS APIs or generating tickets:

1. **Policy Compliance Pre-Check (Mandatory Guardrail):**
   - **Check-Policy-First Rule:** BEFORE generating any ticket or executing any SaaS mutation, the agent MUST evaluate the request against Altostrat Policy Handbook guidelines (`knowledge/`).
   - **Vacation Leave 15-Day Advance Notice Rule (Section 1.2):** For any `Vacation Leave` request, planned dates MUST be discussed and approved at least **15 calendar days in advance**. If an employee requests vacation with less than 15 days notice (e.g., "apply leave for tomorrow" or "create a vacation request starting 3rd of aug 2026 for 3 days" relative to July 30, 2026), direct balance deduction is **STRICTLY BLOCKED**. The agent cites Section 1.2 (`[Altostrat Handbook Section 1.2 Paid Vacation Leave]`) and automatically routes the request as an **Emergency Leave Approval Ticket** in ServiceImmediately for manager approval.
   - **Intent Priority Enforcement:** Leave Application Intents (`apply`, `request`, `book`, `create` + `leave`, `vacation`, `time off`) are evaluated **BEFORE** pure balance query handlers to prevent keyword misclassification.

2. **Commercial Gifts & Entertainment Prohibition (Section 5.2):**
   - Commercial gifts or gift certificates of ANY denomination (specifically including $45 gift cards) are treated as cash equivalents and are **STRICTLY PROHIBITED**. The agent immediately cites Section 5.2 and rejects the transaction.

3. **Reverse Verification Pattern:**
   - **WorkWeek Profile Update:** `update_personal_info` -> `get_personal_info`
   - **WorkWeek Time-Off:** `request_time_off` -> `get_employee_balances`
   - **ServiceImmediately Ticket:** `create_ticket` -> `list_tickets`

---

## 4. Gemini Enterprise A2A Protocol & Schema Specifications

### 4.1. Agent Card Specification (`/.well-known/agent-card.json`)
```json
{
  "name": "hr-agentic-service",
  "description": "Enterprise HR & IT Self-Service Agent for Altostrat. Provides policy guidance, leave processing, and IT ticketing.",
  "version": "1.0.0",
  "protocol_version": "1.0",
  "url": "https://hr-agentic-service-1035563873364.asia-southeast1.run.app",
  "authentication": {
    "type": "OIDC",
    "authorization_url": "https://accounts.google.com/o/oauth2/v2/auth",
    "scopes": ["https://www.googleapis.com/auth/userinfo.email"]
  },
  "capabilities": {
    "streaming": true,
    "push_notifications": false,
    "tools": [
      {
        "name": "query_hr_policy",
        "description": "Queries Altostrat HR handbook for policy rules, sick time, gifts, and notice periods."
      },
      {
        "name": "submit_leave_request",
        "description": "Validates 15-day notice policy and submits leave request to WorkWeek or escalates to ServiceImmediately."
      },
      {
        "name": "manage_it_ticket",
        "description": "Lists, creates, or updates IT and facilities tickets in ServiceImmediately."
      }
    ]
  }
}
```

---

## 5. Dynamic Vector Re-Indexing & Operational Resilience (Sarah Chen Feedback Remediation)

### 5.1. Dynamic Vector Re-Indexing & Compliance Sync Pipeline
To address Sarah Chen's concern regarding stale compliance rules when HR policies update, the architecture incorporates an **Event-Driven Vector Re-Indexing Pipeline**:

```mermaid
sequenceDiagram
    autonumber
    actor HRAdmin as HR Policy Admin
    participant GitGCS as Policy Repo (Git / GCS)
    participant Eventarc as GCP Eventarc / PubSub
    participant CloudRun as Cloud Run Indexer
    participant VectorDB as Vertex AI Vector Search
    participant AgentCache as Cloud Run Memory Cache

    HRAdmin->>GitGCS: Push Updated Policy (e.g. 33.3-generative-ai.md)
    GitGCS->>Eventarc: Trigger Object Finalize Event
    Eventarc->>CloudRun: Webhook POST /api/v1/reindex
    CloudRun->>VectorDB: Chunk, Embed (Text-Embedding-Gecko) & Upsert Vectors
    VectorDB-->>CloudRun: "Index Mutation Acknowledged (SLA <= 5 mins)"
    CloudRun->>AgentCache: Invalidate Policy Cache & Bump Version Tag
    Note over AgentCache: Next User Query Fetches Fresh Grounded Knowledge
```

* **Vector Sync SLA:** Maximum 5-minute propagation delay from policy commit to live Vector Search availability.
* **Cache-Busting & Versioning:** Every vector payload contains a `policy_version_timestamp` metadata field. Cloud Run invalidates in-memory policy caches upon receiving the Eventarc webhook.

---

### 5.2. Operational Resilience, 5xx Error Matrix & Fallback Workflows
To resolve API delays and timeouts during peak traffic, an explicit **5xx Error-Handling Matrix & Graceful Fallback Workflow** is established:

```mermaid
sequenceDiagram
    autonumber
    actor User as Employee / User
    participant Agent as Cloud Run Microservice
    participant SaaS as Mock SaaS Endpoint
    participant DLQ as Cloud Pub/Sub DLQ
    participant SI as ServiceImmediately ITSM

    User->>Agent: Request Leave / Ticket Creation
    Agent->>SaaS: POST /api/v1/workweek/leave (Attempt 1)
    SaaS-->>Agent: 503 Service Unavailable / Timeout
    
    rect rgb(255, 245, 235)
        Note over Agent,SaaS: Exponential Backoff Retry (Max 3 Attempts)
        Agent->>Agent: "Wait 1s (Jitter) -> Retry 2"
        Agent->>SaaS: POST /api/v1/workweek/leave (Attempt 2)
        SaaS-->>Agent: 504 Gateway Timeout
    end

    alt Circuit Breaker Open / Max Retries Exceeded
        Agent->>DLQ: Publish Failed Mutation Event to Dead-Letter Queue
        Agent->>SI: Fallback: Create Emergency Tier-2 Async Ticket
        SI-->>Agent: Ticket Created (ID: INC-99412)
        Agent-->>User: "System temporarily busy. Emergency Ticket INC-99412 created. Manager notified via email."
    end
```

#### Tabular 5xx Error-Handling Matrix
| Error Scenario | HTTP Status / Exception | Detection Criteria | Handling & Retry Strategy | Fallback Workflow (User Experience) |
| :--- | :--- | :--- | :--- | :--- |
| **SaaS Endpoint Outage** | `502 Bad Gateway` / `503 Unavailable` | 3 consecutive failures within 30s | Exponential Backoff (1s, 2s, 4s with 20% jitter). Max 3 retries. | Graceful degradation: Create async fallback ticket in ServiceImmediately; notify user with ticket ID. |
| **Sync Timeout** | `504 Gateway Timeout` (> 5000ms) | HTTP Client Timeout | Circuit Breaker opens for 60s; direct calls bypassed. | Inform user of peak delay; store request in Pub/Sub queue for background processing. |
| **Rate Limit Exceeded** | `429 Too Many Requests` | `Retry-After` Header present | Respect `Retry-After` header value up to 10s maximum. | Request queued automatically; prompt user to wait without losing session state. |
| **Auth Token Expiry** | `401 Unauthorized` | Invalid OBO JWT Signature | Trigger automated token refresh via OAuth token endpoint. | Seamless internal retry without user re-authentication. |

---

## 6. API Throttling, Concurrency & Governance (Alex Rivera Feedback Remediation)

### 6.1. Cloud Run Throttling & Rate-Limiting Parameters
To protect backend microservices from resource exhaustion during peak traffic events, the following rate-limiting parameters are enforced at the Cloud Run ingress and application layers:

```yaml
# Cloud Run Service Configuration (hr-agentic-service)
apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  name: hr-agentic-service
  annotations:
    autoscaling.knative.dev/minScale: "2"
    autoscaling.knative.dev/maxScale: "20"
    run.googleapis.com/execution-environment: gen2
spec:
  template:
    spec:
      containerConcurrency: 80 # Max concurrent requests per instance
      timeoutSeconds: 30
      containers:
      - image: asia-southeast1-docker.pkg.dev/ele001/repo/hr-agentic-service:v18
        resources:
          limits:
            cpu: "2000m"
            memory: "2Gi"
```

* **Per-User Rate Limit:** Maximum **100 requests per minute per user IP/SAML ID** (enforced by Cloud Armor / Rate Limiter Middleware).
* **Concurrency Threshold:** Maximum 80 concurrent requests per Cloud Run instance before autoscaling triggers a new instance (up to 20 instances = 1,600 concurrent connections).
* **OBO Token Revocation Path:** Upon user logout or SAML session termination, the On-Behalf-Of (OBO) JWT token is instantly added to Redis Token Blacklist with TTL=3600s.

---

### 6.2. Observability, Tracing & Disaster Recovery

```mermaid
graph LR
    subgraph obs_engine ["Observability Engine"]
        Agent[Cloud Run Microservice] -->|OpenTelemetry SDK| TraceExporter[Cloud Trace Exporter]
        Agent -->|Structured JSON Logs| LogExporter[Cloud Logging Exporter]
        Agent -->|Prometheus Metrics| MonitoringExporter[Cloud Monitoring Exporter]
    end

    TraceExporter --> TraceDashboard["Trace ID Propagation <br> Client -> Agent -> SaaS"]
    LogExporter --> AlertPolicy["Log-Based Alerts <br> 5xx Error Rate > 2%"]
    MonitoringExporter --> LatencyDashboard["P99 Latency Dashboard <br> SLA < 1500ms"]
```

* **Distributed Tracing:** Every request injects `X-Cloud-Trace-Context` header. OpenTelemetry spans trace execution across A2A Bridge -> Cloud Run Agent -> FastMCP Server -> SaaS Endpoint.
* **Health Probes:**
  * **Liveness Probe:** `GET /healthz/liveness` (checks process status).
  * **Readiness Probe:** `GET /healthz/readiness` (checks FastMCP & Vector Search connectivity).
* **Disaster Recovery (DR) Targets:**
  * **RTO (Recovery Time Objective):** < 15 minutes (Automated Cloud Run deployment across zonal clusters).
  * **RPO (Recovery Point Objective):** < 5 minutes (Stateless microservice with GCS/Vector Search versioning).

---

## 7. Data Modeling, Entity Schemas & Data Lifecycle

### 7.1. Key Entity Definitions (Pydantic Schemas)

#### Leave Application Payload (`VacationLeaveRequest`)
```python
class VacationLeaveRequest(BaseModel):
    employee_id: str = Field(..., description="Unique employee ID (e.g. EMP-10482)")
    leave_type: Literal["Vacation", "Sick", "Parental", "Emergency"]
    start_date: date = Field(..., description="Start date of leave (YYYY-MM-DD)")
    end_date: date = Field(..., description="End date of leave (YYYY-MM-DD)")
    reason: Optional[str] = Field(None, description="Reason for leave request")
    advance_notice_days: int = Field(..., description="Calculated days between current date and start_date")
    requires_emergency_approval: bool = Field(False, description="True if advance_notice_days < 15")
```

#### Standard Error Response Payload (`ErrorResponsePayload`)
```python
class ErrorResponsePayload(BaseModel):
    error_code: str = Field(..., description="Standardized error code (e.g. ERR_SAAS_TIMEOUT, ERR_POLICY_VIOLATION)")
    message: str = Field(..., description="Human-readable error explanation")
    ticket_id: Optional[str] = Field(None, description="Fallback ticket ID if emergency escalation occurred")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    trace_id: str = Field(..., description="Distributed trace ID for troubleshooting")
```

### 7.2. Data Lifecycle & Retention Rules
* **In-Memory Volatility:** Microservice is completely stateless. Session memory resides strictly in Vertex AI Agent Builder session context.
* **Log Retention:** Audit logs stored in Cloud Logging for **365 days** (Compliance requirement for HR transactions).
* **PII Encryption:** Sensitive employee fields (NID, Bank Account) masked at ingestion (`EMP-****82`); data encrypted at rest via CMEK (Customer-Managed Encryption Keys).

---

## 8. Implementation Roadmap, Technical Risk Register & FinOps Model

### 8.1. Phased Delivery Roadmap
```mermaid
gantt
    title MVP 1 Phased Delivery Roadmap
    dateFormat  YYYY-MM-DD
    section Phase 1: Core Agent & Guardrails
    A2A Protocol & Agent Card Setup   :done, p1, 2026-07-01, 2026-07-10
    15-Day Notice Policy Pre-Check    :done, p2, 2026-07-11, 2026-07-20
    section Phase 2: Resilience & Observability
    5xx Error Matrix & Fallback DLQ   :active, p3, 2026-07-21, 2026-08-05
    Dynamic Vector Re-indexing Pipeline:active, p4, 2026-07-25, 2026-08-10
    section Phase 3: Hardening & Go-Live
    Load Testing & Throttling Tuning  : p5, 2026-08-11, 2026-08-20
    Production Deployment & Monitoring: p6, 2026-08-21, 2026-08-30
```

---

### 8.2. Technical Risk Register & Mitigations
| Risk ID | Risk Description | Likelihood | Impact | Mitigation Strategy | Owner |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **RISK-01** | SaaS FastMCP endpoint timeouts during peak morning hours | High | High | Implement Circuit Breaker with 5s timeout + Fallback Ticket creation in ServiceImmediately. | Alex Rivera |
| **RISK-02** | Stale HR policy served to employee after policy revision | Med | High | Eventarc-triggered dynamic vector re-indexing with 5-min SLA & memory cache invalidation. | Sarah Chen |
| **RISK-03** | Prompt injection attempting to bypass 15-day notice rule | Med | High | Hardcoded deterministic pre-check logic in Python code prior to LLM tool execution. | Security CE |

---

### 8.3. FinOps Cost Estimation Model (Monthly Steady State)
| Resource Category | Provisioned Units / Usage | Unit Cost Rate | Estimated Monthly Cost |
| :--- | :--- | :--- | :--- |
| **Cloud Run (2 - 20 instances)** | 1,000,000 vCPU-seconds, 2,000,000 GB-seconds | $0.00002400 / vCPU-sec | ~$65.00 USD |
| **Vertex AI Vector Search** | 1 Index, 10,000 Vectors (e2-standard-2) | $0.10 / node-hour | ~$73.00 USD |
| **Gemini Enterprise Queries** | 50,000 User Sessions / month | Tiered Enterprise License | Included in Corporate Flat Rate |
| **Cloud Logging & Tracing** | 20 GB Log Volume | $0.50 / GB | ~$10.00 USD |
| **Total Estimated Cost** | — | — | **~$148.00 USD / month** |

---

## 9. Document Approval & Sign-off

| Stakeholder Role | Name | Review Decision | Signature / Status | Date |
| :--- | :--- | :--- | :--- | :--- |
| **VP of People Operations** | Sarah Chen | **APPROVED** | *Signed (SLA & Vector Sync Resolved)* | 2026-07-30 |
| **IT Director** | Alex Rivera | **APPROVED** | *Signed (Resilience & Throttling Resolved)* | 2026-07-30 |
| **Lead Solution Architect** | Practice CE Team | **APPROVED** | *Signed (Level 400 Compliant)* | 2026-07-30 |
