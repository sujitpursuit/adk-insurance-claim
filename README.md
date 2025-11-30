# Insurance Claim Agent

A production-ready, multi-agent insurance claims processing system built with **Google Agent Development Kit (ADK)** and **Gemini 2.5 Flash**.

---

## Table of Contents

1. [Problem Statement](#problem-statement)
2. [Solution Overview](#solution-overview)
3. [Architecture](#architecture)
4. [Tech Stack](#tech-stack)
5. [Project Structure](#project-structure)
6. [Database Schema](#database-schema)
7. [Agent Implementation](#agent-implementation)
8. [Tools & Functions](#tools--functions)
9. [Setup Instructions](#setup-instructions)
10. [Configuration](#configuration)
11. [Running the Application](#running-the-application)
12. [Error Handling](#error-handling)
13. [Security Considerations](#security-considerations)

---

## Problem Statement

Traditional insurance claim filing is a fragmented, time-consuming process that frustrates customers and burdens insurers:

- Customers wait on hold for extended periods
- Information must be repeated to multiple representatives
- Manual data entry leads to errors and claim rejections
- No real-time visibility into claim status
- Limited availability outside business hours

**Goal**: Build an intelligent, conversational system that automates the end-to-end claims workflow while maintaining security and data integrity.

---

## Solution Overview

The **Insurance Claim Agent** is a multi-agent system that handles:

1. **Customer Authentication** - Secure identity verification with PIN validation
2. **Policy Management** - Display and selection of customer policies
3. **Claim Filing** - Conversational collection of claim details
4. **Claim Retrieval** - Real-time access to existing claim status
5. **Database Persistence** - Secure storage with transaction management

The system uses **Google's Agent Development Kit (ADK)** to orchestrate specialized agents that collaborate to complete complex workflows.

---

## Architecture

### Multi-Agent Hierarchy

The system implements a **Coordinator Root Agent** that orchestrates three specialized sub-agents:

```
                         +----------------------+
                         |   COORDINATOR AGENT  |
                         |      (Root Agent)    |
                         +----------+-----------+
                                    |
          +-------------------------+-------------------------+
          |                         |                         |
          v                         v                         v
+-------------------+    +------------------------+    +------------------+
| ValidateCustomer  |    | GatherOrDisplayClaim   |    | InsertClaimRecord|
| ShowPolicyAgent   |    | InformationAgent       |    | Agent            |
+-------------------+    +------------------------+    +------------------+
          |                         |                         |
          v                         v                         v
   [Authentication]          [Claim Collection/        [Database Insert]
   [Policy Display]           Retrieval]
```

### Data Flow

```
User Input
    |
    v
[Coordinator Agent] --> Routes to appropriate sub-agent
    |
    +---> [Agent 1: Authentication & Policy Selection]
    |           |
    |           +--> validate_customer() tool
    |           +--> validate_customer_pin() tool
    |           +--> get_customer_policies() tool
    |           |
    |           v
    |     {customer_and_policy_details} --> Session State
    |
    +---> [Agent 2: Claim Information Handler]
    |           |
    |           +--> Checks session state via callback
    |           |
    |           +--> Path A: NEW CLAIM
    |           |       |
    |           |       +--> Collects claim details conversationally
    |           |       +--> Outputs {claim_information_json}
    |           |
    |           +--> Path B: VIEW CLAIMS
    |           |       |
    |           |       +--> get_claims_by_policy() tool
    |           |       +--> Displays existing claims to user
    |           |
    |           v
    |     {claim_information_json} --> Session State (Path A only)
    |
    +---> [Agent 3: Claim Record Insertion]
                |
                +--> insert_claim_record() tool
                |
                v
          Claim Number Returned
```

### State Management

The system uses **InMemorySessionService** for conversation state management:

- `customer_and_policy_details`: Output from Agent 1 (authentication data)
- `claim_information_json`: Output from Agent 2 (claim data)

State is validated via **before_agent_callback** to ensure proper workflow sequencing.

---

## Tech Stack

| Component | Technology |
|-----------|------------|
| **AI Framework** | Google Agent Development Kit (google-adk) |
| **LLM Model** | Gemini 2.5 Flash |
| **Database** | PostgreSQL |
| **DB Adapter** | psycopg2-binary |
| **Environment** | python-dotenv |
| **Runtime** | Python 3.11+ |

---

## Project Structure

```
ZADK/
|
+-- insurance-claim-agent/
|   +-- agent.py              # Main agent implementation
|   +-- __init__.py           # Package initialization
|
+-- requirements.txt          # Python dependencies
+-- .env                      # Environment variables (not in repo)
+-- .gitignore                # Git ignore rules
+-- README.md                 # This file
+-- KAGGLE_PITCH.md           # Competition pitch document
```

---

## Database Schema

### Tables

#### `customer`
| Column | Type | Description |
|--------|------|-------------|
| customer_id | INTEGER | Primary key |
| full_name | VARCHAR | Customer's full name |
| email | VARCHAR | Email address |
| phone | VARCHAR | Phone number |
| license_number | VARCHAR | Driver's license number |
| date_of_birth | DATE | Date of birth |
| pin | VARCHAR | 4-digit PIN for authentication |

#### `policy`
| Column | Type | Description |
|--------|------|-------------|
| policy_id | INTEGER | Primary key |
| customer_id | INTEGER | Foreign key to customer |
| policy_number | VARCHAR | Unique policy identifier (e.g., POL-2024-001) |
| vehicle_make | VARCHAR | Vehicle manufacturer |
| vehicle_model | VARCHAR | Vehicle model |
| vehicle_year | INTEGER | Vehicle year |
| coverage_amount | DECIMAL | Maximum coverage amount |
| premium_amount | DECIMAL | Monthly premium |
| start_date | DATE | Policy start date |
| end_date | DATE | Policy end date |

#### `claim`
| Column | Type | Description |
|--------|------|-------------|
| claim_id | INTEGER | Primary key |
| claim_number | VARCHAR | Unique claim identifier (e.g., CLM-2024-123456) |
| policy_id | INTEGER | Foreign key to policy |
| claim_status | VARCHAR | Status: PENDING, APPROVED, REJECTED, IN_REVIEW |
| claim_amount | DECIMAL | Assessed claim amount |
| claim_details | JSONB | Full claim information as JSON |
| created_at | TIMESTAMP | Record creation timestamp |

### Entity Relationship

```
customer (1) ----< (N) policy (1) ----< (N) claim
```

---

## Agent Implementation

### Agent 1: ValidateCustomerShowPolicyAgent

**Purpose**: Authentication and policy selection

**Location**: `agent.py:483-724`

**Configuration**:
```python
validate_customer_show_policy_agent = LlmAgent(
    name="ValidateCustomerShowPolicyAgent",
    model=Gemini(model="gemini-2.5-flash", retry_options=retry_config),
    description="Validate customer, validate PIN, display policies, determine intent",
    instruction="...",  # Detailed prompt (240 lines)
    tools=[validate_customer, validate_customer_pin, get_customer_policies],
    output_key="customer_and_policy_details",
)
```

**Workflow**:
1. Request customer number (1-6 digits)
2. Validate via `validate_customer()` tool
3. Request 4-digit PIN
4. Validate via `validate_customer_pin()` tool (max 3 attempts)
5. Retrieve policies via `get_customer_policies()` tool
6. Customer selects policy
7. Determine intent: NEW_CLAIM or VIEW_CLAIMS
8. Output customer/policy details to session state

**Output Schema**:
```json
{
  "customer_id": 1,
  "customer_name": "Jane Doe",
  "customer_email": "jane@example.com",
  "customer_phone": "555-1234",
  "selected_policy_id": 1,
  "policy_number": "POL-2024-001",
  "vehicle_info": "2022 Honda Accord",
  "intent": "NEW_CLAIM"
}
```

---

### Agent 2: GatherOrDisplayClaimInformationAgent

**Purpose**: Collect new claim data or retrieve existing claims

**Location**: `agent.py:899-1033`

**Configuration**:
```python
gather_or_display_claim_information_agent = LlmAgent(
    name="GatherOrDisplayClaimInformationAgent",
    model=Gemini(model="gemini-2.5-flash", retry_options=retry_config),
    description="Collects NEW claim or retrieves EXISTING claim information",
    before_agent_callback=check_customer_policy_details,  # State validation
    instruction="...",  # Detailed prompt
    tools=[get_claims_by_policy],
    output_key="claim_information_json",
)
```

**Callback Protection** (`agent.py:732-763`):
```python
def check_customer_policy_details(callback_context: CallbackContext) -> Optional[types.Content]:
    """
    Pre-execution check for required session state.
    Returns Content to skip agent if prerequisites not met.
    """
    if "customer_and_policy_details" not in callback_context.state.to_dict():
        return types.Content(
            parts=[types.Part(text="Please provide customer details first.")],
            role="model"
        )
    return None  # Allow normal execution
```

**New Claim Data Structure**:
```json
{
  "my_policy_info": {
    "policy_number": "POL-2024-001",
    "policyholder_name": "Jane Doe",
    "policyholder_phone": "555-1234",
    "policyholder_email": "jane@example.com"
  },
  "incident_info": {
    "incident_date": "2024-11-20",
    "incident_time": "14:30",
    "location": "123 Main St, City, State"
  },
  "my_vehicle_info": {
    "year": 2022,
    "make": "Honda",
    "model": "Accord",
    "vin": "1HGCV1F34NA000001",
    "license_plate": "ABC-1234",
    "damage_description": "Front bumper damage, headlight broken"
  },
  "accident_details": {
    "description": "Rear-ended at traffic light",
    "police_responded": true,
    "police_report_number": "PR-2024-12345"
  },
  "other_party": {
    "driver_name": "John Smith",
    "driver_phone": "555-5678",
    "driver_license_number": "DL123456",
    "insurance_company": "State Insurance",
    "insurance_policy_number": "SI-789012",
    "vehicle_make": "Toyota",
    "vehicle_model": "Camry",
    "vehicle_license_plate": "XYZ-5678"
  },
  "injuries": {
    "has_injuries": false,
    "description": null
  }
}
```

---

### Agent 3: InsertClaimRecordAgent

**Purpose**: Persist claim records to database

**Location**: `agent.py:1177-1192`

**Configuration**:
```python
insert_claim_record_agent = LlmAgent(
    name="InsertClaimRecordAgent",
    model=Gemini(model="gemini-2.5-flash", retry_options=retry_config),
    description="Inserts claim record after information collection",
    instruction="...",
    tools=[insert_claim_record],
)
```

---

### Root Coordinator Agent

**Purpose**: Orchestrate sub-agents

**Location**: `agent.py:1195-1208`

**Configuration**:
```python
root_agent = LlmAgent(
    name="Coordinator",
    model=Gemini(model="gemini-2.5-flash", retry_options=retry_config),
    description="Coordinates all sub-agents",
    sub_agents=[
        validate_customer_show_policy_agent,
        gather_or_display_claim_information_agent,
        insert_claim_record_agent
    ]
)
```

---

## Tools & Functions

### validate_customer(customer_id: int)

**Location**: `agent.py:121-228`

**Purpose**: Validate customer existence and retrieve profile

**Parameters**:
| Name | Type | Description |
|------|------|-------------|
| customer_id | int | Customer identifier (1-6 digits) |

**Returns**:
```python
# Success
{
    "success": True,
    "message": "Customer validated successfully",
    "customer": {
        "customer_id": 1,
        "full_name": "Jane Doe",
        "email": "jane@example.com",
        "phone": "555-1234",
        "license_number": "DL123456",
        "date_of_birth": "1990-01-15"
    }
}

# Failure
{
    "success": False,
    "message": "Customer ID 99999 not found in system"
}
```

---

### validate_customer_pin(customer_id: int, pin: str)

**Location**: `agent.py:232-343`

**Purpose**: Validate PIN for authenticated access

**Parameters**:
| Name | Type | Description |
|------|------|-------------|
| customer_id | int | Customer identifier |
| pin | str | 4-digit PIN |

**Returns**:
```python
# Success
{
    "success": True,
    "message": "PIN validated successfully",
    "customer_id": 1,
    "full_name": "Jane Doe"
}

# Failure
{
    "success": False,
    "message": "Incorrect PIN"
}
```

---

### get_customer_policies(customer_id: int)

**Location**: `agent.py:347-475`

**Purpose**: Retrieve all policies for a customer

**Parameters**:
| Name | Type | Description |
|------|------|-------------|
| customer_id | int | Customer identifier |

**Returns**:
```python
{
    "success": True,
    "message": "Policies retrieved successfully",
    "customer_id": 1,
    "policy_count": 2,
    "policies": [
        {
            "policy_id": 1,
            "policy_number": "POL-2024-001",
            "vehicle_make": "Honda",
            "vehicle_model": "Accord",
            "vehicle_year": 2022,
            "coverage_amount": 50000.00,
            "premium_amount": 150.00,
            "start_date": "2024-01-01",
            "end_date": "2025-01-01"
        }
    ]
}
```

---

### get_claims_by_policy(policy_id: int)

**Location**: `agent.py:768-893`

**Purpose**: Retrieve all claims for a policy

**Parameters**:
| Name | Type | Description |
|------|------|-------------|
| policy_id | int | Policy identifier |

**Returns**:
```python
{
    "success": True,
    "message": "Claims retrieved successfully",
    "policy_id": 1,
    "claim_count": 1,
    "claims": [
        {
            "claim_number": "CLM-2024-123456",
            "claim_status": "PENDING",
            "claim_amount": 5500.00,
            "claim_details": { ... },
            "created_at": "2024-11-20 14:30:00"
        }
    ]
}
```

---

### insert_claim_record(policy_id: int, claim_details: str)

**Location**: `agent.py:1047-1175`

**Purpose**: Insert new claim into database

**Parameters**:
| Name | Type | Description |
|------|------|-------------|
| policy_id | int | Policy identifier |
| claim_details | str | JSON string with claim information |

**Claim Number Generation** (`agent.py:1037-1045`):
```python
def generate_claim_number() -> str:
    timestamp = datetime.now()
    year = timestamp.year
    unique_id = int(timestamp.timestamp() * 1000) % 1000000
    return f"CLM-{year}-{unique_id:06d}"
```

**Returns**:
```python
# Success
{
    "success": True,
    "message": "Claim created successfully",
    "claim_number": "CLM-2024-123456"
}

# Failure
{
    "success": False,
    "message": "Invalid policy_id 999. Policy does not exist."
}
```

---

## Setup Instructions

### Prerequisites

- Python 3.11 or higher
- PostgreSQL database
- Google Cloud account with Gemini API access

### Step 1: Clone the Repository

```bash
git clone <repository-url>
cd ZADK
```

### Step 2: Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Set Up PostgreSQL Database

Create the required tables:

```sql
-- Create customer table
CREATE TABLE customer (
    customer_id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    license_number VARCHAR(50),
    date_of_birth DATE,
    pin VARCHAR(10)
);

-- Create policy table
CREATE TABLE policy (
    policy_id SERIAL PRIMARY KEY,
    customer_id INTEGER REFERENCES customer(customer_id),
    policy_number VARCHAR(50) UNIQUE NOT NULL,
    vehicle_make VARCHAR(50),
    vehicle_model VARCHAR(50),
    vehicle_year INTEGER,
    coverage_amount DECIMAL(12, 2),
    premium_amount DECIMAL(10, 2),
    start_date DATE,
    end_date DATE
);

-- Create claim table
CREATE TABLE claim (
    claim_id SERIAL PRIMARY KEY,
    claim_number VARCHAR(50) UNIQUE NOT NULL,
    policy_id INTEGER REFERENCES policy(policy_id),
    claim_status VARCHAR(20) DEFAULT 'PENDING',
    claim_amount DECIMAL(12, 2),
    claim_details JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes
CREATE INDEX idx_policy_customer ON policy(customer_id);
CREATE INDEX idx_claim_policy ON claim(policy_id);
CREATE INDEX idx_claim_status ON claim(claim_status);
```

### Step 5: Insert Sample Data

```sql
-- Insert sample customer
INSERT INTO customer (full_name, email, phone, license_number, date_of_birth, pin)
VALUES ('Jane Doe', 'jane@example.com', '555-1234', 'DL123456', '1990-01-15', '5678');

-- Insert sample policy
INSERT INTO policy (customer_id, policy_number, vehicle_make, vehicle_model, vehicle_year, coverage_amount, premium_amount, start_date, end_date)
VALUES (1, 'POL-2024-001', 'Honda', 'Accord', 2022, 50000.00, 150.00, '2024-01-01', '2025-01-01');
```

### Step 6: Configure Environment Variables

Create a `.env` file in the project root:

```env
# Google AI API Key
GOOGLE_API_KEY=your_gemini_api_key_here

# PostgreSQL Connection String
DATABASE_URL=postgresql://username:password@localhost:5432/insurance_db
```

---

## Configuration

### Retry Configuration

The system implements exponential backoff for API resilience (`agent.py:111-116`):

```python
retry_config = types.HttpRetryOptions(
    attempts=5,              # Maximum retry attempts
    exp_base=7,              # Delay multiplier
    initial_delay=1,         # Initial delay (seconds)
    http_status_codes=[429, 500, 503, 504]  # Retry on these errors
)
```

### Session Configuration

```python
APP_NAME = "InsurancePolicyClaimApp"
USER_ID = "demo_user"

session_service = InMemorySessionService()

runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,
    session_service=session_service,
)
```

---

## Running the Application

### Start the Agent

```bash
cd ZADK
python -m insurance-claim-agent.agent
```

### Using ADK Web Interface

```bash
adk web
```

Navigate to `http://localhost:8000` to interact with the agent via the web UI.

### Programmatic Usage

```python
from insurance_claim_agent.agent import runner, session_service

# Create a session
session = session_service.create_session(
    app_name="InsurancePolicyClaimApp",
    user_id="demo_user"
)

# Send a message
response = runner.run(
    session_id=session.id,
    user_message="Hello, I need to file a claim"
)

print(response)
```

---

## Error Handling

The system implements comprehensive error handling:

### Database Errors
- Connection failures return descriptive error messages
- Transaction rollback on insert failures
- Foreign key validation with clear error messages

### Authentication Errors
- Invalid customer ID handling
- PIN attempt tracking (3 attempts max)
- Missing PIN handling

### Validation Errors
- JSON format validation before database insert
- Date format validation with multiple format support

---

## Security Considerations

1. **Authentication Flow**: Two-factor verification (Customer ID + PIN)
2. **Attempt Limiting**: Maximum 3 PIN attempts before lockout
3. **State Validation**: Callback checks ensure proper workflow sequence
4. **No Data Exposure**: Policy information hidden until PIN validation
5. **Transaction Safety**: Database operations use proper commit/rollback
6. **Environment Variables**: Sensitive credentials stored in `.env` (not in repo)

---

## License

This project is submitted for the Google ADK Kaggle Competition.

---

## Acknowledgments

- Google Agent Development Kit (ADK) Team
- Gemini AI Model
- PostgreSQL Community
