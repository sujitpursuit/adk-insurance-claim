# Insurance Claim Agent: AI-Powered Claims Processing with Multi-Agent Orchestration

## The Problem

The insurance claims process is fundamentally broken. When a customer experiences a vehicle accident, they face an overwhelming bureaucratic maze at their most vulnerable moment. Traditional claim filing involves:

- **Long wait times**: Hours on hold with call centers, often during limited business hours
- **Repetitive data entry**: Customers re-explain their situation to multiple representatives
- **Fragmented workflows**: Information gets lost between departments, causing delays
- **Opaque status tracking**: Customers have no visibility into where their claim stands
- **Error-prone manual processes**: Human agents make transcription errors, leading to claim rejections

According to industry reports, the average auto insurance claim takes 30+ days to resolve, with customers making an average of 5 follow-up calls. This inefficiency costs insurers billions annually while destroying customer trust and loyalty.

**The core question**: How can a frustrating, multi-day process be transformed into an intuitive, conversational experience that takes minutes?

---

## The Solution: Multi-Agent Orchestration

The **Insurance Claim Agent** is a production-ready, AI-powered claims processing system built using **Google's Agent Development Kit (ADK)** with **Gemini 2.5 Flash**. Rather than a monolithic chatbot, a sophisticated **multi-agent architecture** was designed where specialized AI agents collaborate to handle the complete claims lifecycle.

### Why Agents? Why Now?

Traditional automation solves narrow, well-defined tasks. Insurance claims are different - they require:

1. **Context preservation** across multi-turn conversations
2. **Security-aware authentication** workflows
3. **Domain-specific reasoning** about policies, coverage, and claim validity
4. **Branching logic** based on customer intent
5. **Database integration** with real-time data operations

A single LLM prompt cannot handle this complexity reliably. **Agents** - autonomous AI entities with specific responsibilities, tools, and memory - are the natural architectural choice.

---

## Architecture: The Agent Hierarchy

The system implements a **Coordinator Root Agent** that orchestrates three specialized sub-agents:

```
                 [COORDINATOR ROOT AGENT]
                          |
       +------------------+------------------+
       |                  |                  |
       v                  v                  v
[AUTHENTICATION]  [CLAIM INFORMATION]  [CLAIM RECORD]
    [AGENT]            [AGENT]            [AGENT]
```

### Agent 1: ValidateCustomerShowPolicyAgent

**Role**: Security gatekeeper and policy navigator

**Tools**: `validate_customer`, `validate_customer_pin`, `get_customer_policies`

This agent handles the critical first interaction:

- Validates customer identity via Customer ID lookup
- Implements **PIN-based authentication** with 3-attempt lockout
- Retrieves and displays all active policies from the database
- Guides customers to select the relevant policy
- Determines customer intent: file a new claim or view existing claims

**Why an agent?** Authentication requires stateful, multi-turn dialogue with security constraints. The agent maintains conversation context, tracks failed attempts, and only reveals sensitive policy information after successful verification.

### Agent 2: GatherOrDisplayClaimInformationAgent

**Role**: Intelligent information collector and retrieval specialist

**Tools**: `get_claims_by_policy`

Based on customer intent, this agent follows one of two paths:

**Path A - New Claim Filing**:
Conversationally collects comprehensive claim details:

- Incident date, time, and location
- Vehicle damage description
- Other party information (if applicable)
- Police report numbers
- Injury information

**Path B - Claim Status Inquiry**:
Retrieves and presents existing claims with full details including status (PENDING, APPROVED, REJECTED, IN_REVIEW).

**Why an agent?** Claim information gathering is inherently conversational. The agent adapts to partial information, asks clarifying questions, and validates data formats in real-time - impossible with static forms.

### Agent 3: InsertClaimRecordAgent

**Role**: Database persistence specialist

**Tools**: `insert_claim_record`

This agent receives the structured claim data and:

- Validates all required fields
- Generates unique claim numbers (CLM-YYYY-NNNNNN format)
- Persists to PostgreSQL with transaction safety
- Returns confirmation with claim reference number

**Why an agent?** Database operations require error handling, retry logic, and user-friendly error messages. The agent abstracts database complexity into natural language confirmations.

---

## Technical Implementation

**Core Stack**:

- **Framework**: Google Agent Development Kit (google-adk)
- **AI Model**: Gemini 2.5 Flash
- **Database**: PostgreSQL with psycopg2
- **Session**: InMemorySessionService for conversation state

**Database Schema**:

- `customer`: Customer profiles with authentication credentials
- `policy`: Vehicle policies with coverage details
- `claim`: Claims with full incident information as JSON

**Security Features**:

- PIN validation with attempt limiting
- No policy data exposed before authentication
- JSON validation before database insertion
- Foreign key integrity enforcement

---

## Future Enhancements: AI-Powered Photo Analysis

The next evolution of the Insurance Claim Agent will introduce **visual damage assessment** - transforming how customers report vehicle damage.

### The Vision: Show, Don't Tell

Today, customers struggle to describe vehicle damage accurately. Terms like "front bumper dent" or "side panel scratch" are subjective and often misinterpreted. The planned enhancement flips this paradigm:

**Customers simply upload photos. The AI does the rest.**

A new **Damage Analysis Agent** will leverage Gemini's multimodal capabilities to automatically identify damaged vehicle parts, detect damage types (dents, scratches, cracks), assess severity levels, and generate structured damage reports. The agent will present findings conversationally, allowing customers to confirm or correct the assessment before the report is attached to their claim record.

**Why an agent?** Damage assessment requires visual reasoning, domain knowledge about vehicle anatomy, and conversational confirmation. The agent combines multimodal AI capabilities with interactive dialogue to ensure accurate, customer-verified damage documentation.

### Benefits of Photo-Based Reporting

- **For Customers**: No technical jargon needed - just upload photos and confirm the AI's assessment
- **For Insurers**: Standardized documentation, reduced fraud through visual verification, and faster triage
- **For Adjusters**: Pre-analyzed reports with photo evidence, freeing them to focus on complex cases

---

## The Value Proposition

### For Customers:

- **24/7 availability**: File claims anytime, no hold times
- **Natural conversation**: No forms, no jargon - just talk
- **Instant confirmation**: Get claim numbers immediately
- **Transparency**: View all claim statuses in one place
- **Visual reporting** (coming soon): Upload photos instead of describing damage

### For Insurers:

- **Reduced operational costs**: Automate routine claim intake
- **Improved data quality**: AI-guided collection reduces errors
- **Faster processing**: Structured data enables automated triage
- **Scalability**: Handle claim surges without staffing changes
- **Visual evidence** (coming soon): Photo-based damage assessment from first contact

### For the Industry:

This project demonstrates that **agentic AI** is ready for production insurance workflows. The multi-agent pattern provides:

- **Modularity**: Add new agents for fraud detection, damage assessment, etc.
- **Testability**: Each agent can be evaluated independently
- **Maintainability**: Clear separation of concerns

---

## Project Journey

This project began with a simple observation: filing an insurance claim shouldn't require a law degree. Several approaches were explored:

1. **Single-agent approach**: Too much responsibility, prone to confusion
2. **RAG-based Q&A**: Good for information retrieval, but couldn't handle workflows
3. **Multi-agent orchestration**: The right abstraction for complex, stateful processes

Building with Google's ADK provided the necessary infrastructure - agent composition, session management, and Gemini integration - allowing focus on the domain-specific logic.

The planned photo analysis feature represents the next logical step: moving from text-based damage descriptions to visual evidence that speaks for itself.

---

## Conclusion

The Insurance Claim Agent proves that **agents are not just chatbots with extra steps** - they are a fundamentally different paradigm for building AI systems that can reason, remember, and act within complex workflows.

By decomposing the claims process into specialized agents with clear responsibilities and database tools, a system was created that is:

- **Secure**: Authentication-first with attempt limiting
- **Reliable**: Stateful with transaction safety
- **Extensible**: Ready for additional agents (photo analysis, fraud detection, document processing)
- **Human-centered**: Conversational, not bureaucratic

With the upcoming photo-based damage reporting, the project pushes toward a future where filing a claim is as simple as snapping a few pictures and having a brief conversation.

The future of insurance is agentic. This project is a working blueprint.
