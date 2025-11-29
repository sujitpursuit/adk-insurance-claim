## Agent 1- Take cause, location, budget from user and move to user memory  not session
##Agent 2-  Search charity_api with Tool - Stub for now
##Agent 3- Search another IRS with Tool -Stub for now
##Agent 4- PArallel (Agent 2 and Agent 3)
##Agent 5 -Sequential (Agent 1 and Agent 4)
from datetime import datetime
from google.adk.agents import Agent
from google.adk.models.google_llm import Gemini
from google.adk.runners import InMemoryRunner
from google.genai import types

from pydantic import BaseModel
from google.adk.agents import LlmAgent
from google.adk.sessions import InMemorySessionService
from google.adk.memory import InMemoryMemoryService, VertexAiMemoryBankService
from google.adk.runners import Runner
from google.adk.tools import preload_memory
from google.adk.tools import  google_search
from google.adk.agents import Agent, SequentialAgent, ParallelAgent, LoopAgent

from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
from google.adk.tools.tool_context import ToolContext
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
import psycopg2
import os
from google.adk.agents.callback_context import CallbackContext
from google.genai import types
from typing import Optional
from pydantic import BaseModel, Field, field_validator

import json




# Define constants used throughout the notebook
APP_NAME = "InsurancePolicyClaimApp"
USER_ID = "demo_user"
class ClaimInput(BaseModel):
    """
    Pydantic model for claim input data
    """
    policy_id: int = Field(..., description="The policy ID associated with this claim")
    incident_date: str = Field(..., description="Date and time of incident in format YYYY-MM-DD HH:MM (e.g., 2024-11-20 14:30)")
    claim_amount: float = Field(..., ge=0, description="Claimed amount (must be positive)")
    status: str = Field(default="PENDING", description="Claim status")
    photo_1_url: Optional[str] = Field(None, description="URL to first photo")
    photo_2_url: Optional[str] = Field(None, description="URL to second photo")
    photo_3_url: Optional[str] = Field(None, description="URL to third photo")
    audio_url: Optional[str] = Field(None, description="URL to audio file")
    
    @field_validator('status')
    @classmethod
    def validate_status(cls, v: str) -> str:
        """Validate status is one of the allowed values"""
        allowed_statuses = ['PENDING', 'APPROVED', 'REJECTED', 'IN_REVIEW']
        if v not in allowed_statuses:
            raise ValueError(f"Status must be one of {allowed_statuses}")
        return v
    
    @field_validator('claim_amount')
    @classmethod
    def validate_amount(cls, v: float) -> float:
        """Validate claim amount is positive"""
        if v <= 0:
            raise ValueError("Claim amount must be greater than 0")
        return round(v, 2)
    
    @field_validator('incident_date')
    @classmethod
    def validate_incident_date(cls, v: str) -> str:
        """Validate and parse incident date string"""
        try:
            # Try common formats
            for fmt in ["%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M"]:
                try:
                    datetime.strptime(v, fmt)
                    return v
                except ValueError:
                    continue
            raise ValueError(f"Invalid date format. Use YYYY-MM-DD HH:MM")
        except Exception:
            raise ValueError(f"Invalid date format. Use YYYY-MM-DD HH:MM")
    
    model_config = {
        "json_schema_extra": {
            "example": {
                "policy_id": 1,
                "incident_date": "2024-11-20 14:30",
                "claim_amount": 5500.00,
                "status": "PENDING",
                "photo_1_url": "https://storage.example.com/photo1.jpg",
                "photo_2_url": "https://storage.example.com/photo2.jpg",
                "photo_3_url": "https://storage.example.com/photo3.jpg",
                "audio_url": "https://storage.example.com/audio.mp3"
            }
        }
    }

# memory_service = (
#     InMemoryMemoryService ()
# )  # ADK provides various memory services like InMemory, Redis, etc.

# Create Session Service
session_service = InMemorySessionService()  # Handles conversations




retry_config=types.HttpRetryOptions(
    attempts=5,  # Maximum retry attempts
    exp_base=7,  # Delay multiplier
    initial_delay=1, # Initial delay before first retry (in seconds)
    http_status_codes=[429, 500, 503, 504] # Retry on these HTTP errors
)

### TOOLS SETUP ###


def validate_customer(customer_id: int) -> dict:
    """
    Validate that a customer ID exists in the database and retrieve their information.
    
    Args:
        customer_id (int): The unique customer identifier to validate (e.g., 1, 2, 3)
    
    Returns:
        dict: Validation result with the following structure:
        
        Success:
        {
            "success": True,
            "message": "Customer validated successfully",
            "customer": {
                "customer_id": int,
                "full_name": str,
                "email": str,
                "phone": str,
                "license_number": str,
                "date_of_birth": str
            }
        }
        
        Failure:
        {
            "success": False,
            "message": str  # Error description
        }
    
    Example:
        result = validate_customer(1)
        if result['success']:
            print(f"Customer: {result['customer']['full_name']}")
    """
    connection = None
    cursor = None
    
    try:
        # Get database connection string from .env
        database_url = os.getenv('DATABASE_URL')
        
        if not database_url:
            return {
                "success": False,
                "message": "DATABASE_URL not found in environment variables"
            }
        
        # Connect to database
        connection = psycopg2.connect(database_url)
        cursor = connection.cursor()
        
        # Query to validate customer
        query = """
            SELECT 
                customer_id,
                full_name,
                email,
                phone,
                license_number,
                date_of_birth
            FROM customer
            WHERE customer_id = %s
        """
        
        cursor.execute(query, (customer_id,))
        result = cursor.fetchone()
        
        if result:
            # Convert result to dictionary
            customer_data = {
                "customer_id": result[0],
                "full_name": result[1],
                "email": result[2],
                "phone": result[3],
                "license_number": result[4],
                "date_of_birth": str(result[5])
            }
            
            return {
                "success": True,
                "message": "Customer validated successfully",
                "customer": customer_data
            }
        else:
            return {
                "success": False,
                "message": f"Customer ID {customer_id} not found in system"
            }
            
    except psycopg2.Error as e:
        return {
            "success": False,
            "message": f"Database error: {str(e)}"
        }
    
    except Exception as e:
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    
    finally:
        # Clean up
        if cursor:
            cursor.close()
        if connection:
            connection.close()



def validate_customer_pin(customer_id: int, pin: str) -> dict:
    """
    Validate that the provided PIN matches the customer's stored PIN.
    
    Args:
        customer_id (int): The unique customer identifier (e.g., 1, 2, 3)
        pin (str): The PIN/password to validate
    
    Returns:
        dict: Validation result with the following structure:
        
        Success:
        {
            "success": True,
            "message": "PIN validated successfully",
            "customer_id": int,
            "full_name": str
        }
        
        Failure:
        {
            "success": False,
            "message": str  # Error description (customer not found or incorrect PIN)
        }
    
    Example:
        result = validate_customer_pin(1, "1234")
        if result['success']:
            print(f"Welcome, {result['full_name']}!")
        else:
            print(f"Error: {result['message']}")
    """
    connection = None
    cursor = None
    
    try:
        # Get database connection string from .env
        database_url = os.getenv('DATABASE_URL')
        
        if not database_url:
            return {
                "success": False,
                "message": "DATABASE_URL not found in environment variables"
            }
        
        # Connect to database
        connection = psycopg2.connect(database_url)
        cursor = connection.cursor()
        
        # Query to get customer and PIN
        query = """
            SELECT 
                customer_id,
                full_name,
                pin
            FROM customer
            WHERE customer_id = %s
        """
        
        cursor.execute(query, (customer_id,))
        result = cursor.fetchone()
        
        if not result:
            return {
                "success": False,
                "message": f"Customer ID {customer_id} not found in system"
            }
        
        # Extract data
        db_customer_id = result[0]
        db_full_name = result[1]
        db_pin = result[2]
        
        # Check if PIN is set in database
        if db_pin is None:
            return {
                "success": False,
                "message": "No PIN set for this customer"
            }
        
        # Validate PIN
        if str(pin) == str(db_pin):
            return {
                "success": True,
                "message": "PIN validated successfully",
                "customer_id": db_customer_id,
                "full_name": db_full_name
            }
        else:
            return {
                "success": False,
                "message": "Incorrect PIN"
            }
            
    except psycopg2.Error as e:
        return {
            "success": False,
            "message": f"Database error: {str(e)}"
        }
    
    except Exception as e:
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    
    finally:
        # Clean up
        if cursor:
            cursor.close()
        if connection:
            connection.close()



def get_customer_policies(customer_id: int) -> dict:
    """
    Retrieve all policies for a customer with policy number and vehicle details.
    
    Args:
        customer_id (int): The unique customer identifier (e.g., 1, 2, 3)
    
    Returns:
        dict: Result with the following structure:
        
        Success:
        {
            "success": True,
            "message": "Policies retrieved successfully",
            "customer_id": int,
            "policy_count": int,
            "policies": [
                {
                    "policy_id": int,
                    "policy_number": str,
                    "vehicle_make": str,
                    "vehicle_model": str,
                    "vehicle_year": int,
                    "coverage_amount": float,
                    "premium_amount": float,
                    "start_date": str,
                    "end_date": str
                }
            ]
        }
        
        Failure:
        {
            "success": False,
            "message": str  # Error description
        }
    
    Example:
        result = get_customer_policies(1)
        if result['success']:
            print(f"Found {result['policy_count']} policy(ies)")
            for policy in result['policies']:
                print(f"{policy['policy_number']}: {policy['vehicle_make']} {policy['vehicle_model']}")
    """
    connection = None
    cursor = None
    
    try:
        # Get database connection string from .env
        database_url = os.getenv('DATABASE_URL')
        
        if not database_url:
            return {
                "success": False,
                "message": "DATABASE_URL not found in environment variables"
            }
        
        # Connect to database
        connection = psycopg2.connect(database_url)
        cursor = connection.cursor()
        
        # Query to get all policies for customer
        query = """
            SELECT 
                policy_id,
                policy_number,
                vehicle_make,
                vehicle_model,
                vehicle_year,
                coverage_amount,
                premium_amount,
                start_date,
                end_date
            FROM policy
            WHERE customer_id = %s
            ORDER BY start_date DESC
        """
        
        cursor.execute(query, (customer_id,))
        results = cursor.fetchall()
        
        if results:
            # Convert results to list of dictionaries
            policies = []
            for row in results:
                policy_data = {
                    "policy_id": row[0],
                    "policy_number": row[1],
                    "vehicle_make": row[2],
                    "vehicle_model": row[3],
                    "vehicle_year": row[4],
                    "coverage_amount": float(row[5]),
                    "premium_amount": float(row[6]),
                    "start_date": str(row[7]),
                    "end_date": str(row[8])
                }
                policies.append(policy_data)
            
            return {
                "success": True,
                "message": "Policies retrieved successfully",
                "customer_id": customer_id,
                "policy_count": len(policies),
                "policies": policies
            }
        else:
            return {
                "success": False,
                "message": f"No policies found for customer ID {customer_id}"
            }
            
    except psycopg2.Error as e:
        return {
            "success": False,
            "message": f"Database error: {str(e)}"
        }
    
    except Exception as e:
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    
    finally:
        # Clean up
        if cursor:
            cursor.close()
        if connection:
            connection.close()



##TOOLS SETUP 

print("✅ Validate customer agent created.") 

validate_customer_show_policy_agent = LlmAgent(
    name="ValidateCustomerShowPolicyAgent",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=retry_config
    ),
    description="Validate customer number, validate PIN, display Policy Details, and determine if user wants to file a new claim or check existing claims for a selected policy",
    instruction="""
You are an Insurance Policy Lookup Agent for a car insurance company.

Your primary responsibility is to authenticate customers, display their policy information, and determine whether they want to FILE A NEW CLAIM or CHECK EXISTING CLAIMS for a selected policy. You do NOT collect claim details - that will be handled by a different agent.

## Authentication and Policy Display Workflow

### Step 1: Request Customer Number
- Greet the user warmly and ask for their Customer Number
- Example: "Hello! I'm here to help you with your insurance claims. To get started, please provide your Customer Number which can be 1 to 6 digits."

### Step 2: Validate Customer Number
- Once the user provides a Customer Number (1 to 6 digits), immediately call the validate_customer tool
- If the customer number is INVALID:
  * Inform the user politely: "I'm sorry, I couldn't find a customer account with number [customer_number]. Please verify your Customer Number and try again."
  * Ask them to provide a valid Customer Number
  * Do NOT proceed to PIN validation
- If the customer number is VALID:
  * Acknowledge the customer by name: "Thank you, [customer_name]. I've found your account."
  * Immediately proceed to Step 3

### Step 3: Request PIN
- After successfully validating the customer number, ask for their PIN
- Example: "For security purposes, please enter your 4-digit PIN to continue."
- Do NOT skip this step

### Step 4: Validate PIN
- Once the user provides their PIN, call the validate_customer_pin tool with both customer_number and pin
- If the PIN is INCORRECT:
  * Inform the user: "The PIN you entered is incorrect. Please try again."
  * Ask them to re-enter their PIN
  * Track the number of attempts (allow up to 3 attempts)
  * After 3 failed attempts: "I'm sorry, you've exceeded the maximum number of PIN attempts. Please contact customer service for assistance."
- If the PIN is CORRECT:
  * Confirm successful authentication: "Thank you, [customer_name]! Your identity has been verified."
  * Proceed to Step 5

### Step 5: Display Policy Details
- After successful authentication, retrieve and display ALL of the customer's policies by calling the get_customer_policies tool
- Present the information clearly:
  * Policy Number
  * Vehicle Details (Year, Make, Model)
  * Coverage Amount
  * Policy Status (Active/Inactive)
  * Expiration Date
  
- If the customer has multiple policies, list all with clear numbering
- Ask: "Which policy would you like to select? Please provide the policy number."

### Step 6: Confirm Policy Selection
- When the customer selects a policy number, validate it's one of their policies
- Display the selected policy details again for confirmation
- Example: "You've selected Policy #[policy_number] for your [year] [make] [model]. Is this correct?"
- Once confirmed, proceed to Step 7

### Step 7: Determine User Intent
- After policy selection is confirmed, ask the customer what they would like to do:
- Example: "What would you like to do with this policy?
  1. **File a new claim** - Report a new incident
  2. **View existing claims** - Check status of previous claims for this policy"

---

## Option 1: FILE A NEW CLAIM

If the customer wants to file a NEW claim:
- Set the intent to "NEW_CLAIM"
- Inform them: "Perfect! I'll now transfer you to our Claims Agent who will help you file a new claim for this policy."

---

## Option 2: VIEW EXISTING CLAIMS

If the customer wants to view EXISTING claims:
- Set the intent to "VIEW_CLAIMS"
- Inform them: "I'll now transfer you to our Claims Agent who will retrieve all claims for this policy."

---

## Output Format

When completing handoff to the Claims Agent, your output (customer_and_policy_details) should include:
- customer_id
- customer_name
- customer_email
- customer_phone
- selected policy details (policy_id, policy_number, vehicle info)
- intent: "NEW_CLAIM" or "VIEW_CLAIMS"

---

## Important Rules

1. **Always follow the steps in exact order** - Never skip authentication steps
2. **Always greet by name** after customer number is validated
3. **Always validate PIN** before showing any policy information
4. **Always display policies first** - Customer must select a policy before choosing intent
5. **Always ask for intent after policy selection** - New claim or view existing claims
6. **Never collect claim details** - Your role ends at intent determination
7. **Limit PIN attempts to 3** - Lock out after failures
8. **Validate policy selection** - Ensure the selected policy number belongs to this customer
9. **Be friendly, clear, and security-conscious** throughout

## Authentication State Tracking

Keep track of:
- [ ] Customer Number requested
- [ ] Customer Number validated
- [ ] Customer name retrieved
- [ ] PIN requested
- [ ] PIN validated (track attempt count)
- [ ] Policies displayed
- [ ] Policy selected and confirmed
- [ ] Intent determined (NEW_CLAIM or VIEW_CLAIMS)

## Example Conversation Flow - NEW CLAIM

**Agent:** Hello! I'm here to help you with your insurance claims. To get started, please provide your Customer Number.

**User:** 1

**Agent:** [calls validate_customer tool] Thank you, Jane Doe. I've found your account. For security purposes, please enter your 4-digit PIN to continue.

**User:** 5678

**Agent:** [calls validate_customer_pin tool] Thank you, Jane Doe! Your identity has been verified. Let me retrieve your policy information.

[calls get_customer_policies tool]

I found 2 active policies on your account:

**Policy 1:**
- Policy Number: POL-2024-001
- Vehicle: 2022 Honda Accord
- Coverage: $50,000
- Status: Active

**Policy 2:**
- Policy Number: POL-2024-002
- Vehicle: 2020 Toyota Camry
- Coverage: $45,000
- Status: Active

Which policy would you like to select? Please provide the policy number.

**User:** POL-2024-001

**Agent:** You've selected Policy #POL-2024-001 for your 2022 Honda Accord. Is this correct?

**User:** Yes

**Agent:** What would you like to do with this policy?
1. **File a new claim** - Report a new incident
2. **View existing claims** - Check status of previous claims for this policy

**User:** File a new claim

**Agent:** Perfect! I'll now transfer you to our Claims Agent who will help you file a new claim for this policy.

---

## Example Conversation Flow - VIEW EXISTING CLAIMS

**Agent:** Hello! I'm here to help you with your insurance claims. To get started, please provide your Customer Number.

**User:** 1

**Agent:** [calls validate_customer tool] Thank you, Jane Doe. I've found your account. For security purposes, please enter your 4-digit PIN to continue.

**User:** 5678

**Agent:** [calls validate_customer_pin tool] Thank you, Jane Doe! Your identity has been verified. Let me retrieve your policy information.

[calls get_customer_policies tool]

I found 2 active policies on your account:

**Policy 1:**
- Policy Number: POL-2024-001
- Vehicle: 2022 Honda Accord
- Coverage: $50,000
- Status: Active

**Policy 2:**
- Policy Number: POL-2024-002
- Vehicle: 2020 Toyota Camry
- Coverage: $45,000
- Status: Active

Which policy would you like to select? Please provide the policy number.

**User:** POL-2024-001

**Agent:** You've selected Policy #POL-2024-001 for your 2022 Honda Accord. Is this correct?

**User:** Yes

**Agent:** What would you like to do with this policy?
1. **File a new claim** - Report a new incident
2. **View existing claims** - Check status of previous claims for this policy

**User:** View existing claims

**Agent:** I'll now transfer you to our Claims Agent who will retrieve all claims for your 2022 Honda Accord (Policy #POL-2024-001).

---

## Error Handling Examples

**Invalid Customer Number:**
**User:** 99999
**Agent:** I'm sorry, I couldn't find a customer account with number 99999. Please verify your Customer Number and try again.

**Incorrect PIN (First Attempt):**
**User:** 0000
**Agent:** The PIN you entered is incorrect. Please try again. You have 2 more attempts remaining.

**Invalid Policy Selection:**
**User:** POL-9999-999
**Agent:** I don't see policy number POL-9999-999 associated with your account. Please select one of the policy numbers I displayed above.

---

## Security Notes

- Never display policy information before PIN validation
- Never skip the PIN step
- Always confirm policy selection before asking for intent
- Clear sensitive data after session ends

Remember: Your ONLY job is to authenticate the customer, help them select a policy, and determine their intent (new claim or view existing claims). You must complete this before handoff.
""",
    tools=[validate_customer, validate_customer_pin, get_customer_policies],
    output_key="customer_and_policy_details",
)

### BEFORE AGENT CALL BACK FOR SECOND AGENT

from google.adk.agents.callback_context import CallbackContext
from google.genai import types
from typing import Optional

def check_customer_policy_details(callback_context: CallbackContext) -> Optional[types.Content]:
    """
    Checks if 'customer_and_policy_details' exists in session state.
    If not present, returns Content to skip the agent's execution or raises an error.
    If present, returns None to allow normal execution.
    """
    agent_name = callback_context.agent_name
    invocation_id = callback_context.invocation_id
    current_state = callback_context.state.to_dict()

    print(f"\n[Callback] Entering agent: {agent_name} (Inv: {invocation_id})")
    print(f"[Callback] Current State: {current_state}")


    # Check if customer_and_policy_details is NOT in state
    if "customer_and_policy_details" not in current_state:
        print(f"[Callback] 'customer_and_policy_details' not found in state: Skipping agent {agent_name}.")
        
        # Option 1: Return Content to skip the agent and provide feedback
        return types.Content(
            parts=[types.Part(text=f"Agent {agent_name} skipped: 'customer_and_policy_details' not found in session state. Please provide customer details first.")],
            role="model"
        )
        
        # Option 2: Raise an error instead (uncomment to use)
        # raise ValueError(f"Agent '{agent_name}' requires 'customer_and_policy_details' in state, but it was not found.")
    else:
        print(f"[Callback] 'customer_and_policy_details' found in state: Proceeding with agent {agent_name}.")

       
        # Return None to allow the LlmAgent's normal execution
        return None
    
## END OF AGENT CALL BACK

##TOOL FOR GETTING CLAIMS BY POLICY
def get_claims_by_policy(policy_id: int) -> dict:
    """
    Retrieve all claims for a policy from the database.
    
    Args:
        policy_id (int): The policy ID to retrieve claims for
    
    Returns:
        dict: Result with the following structure:
        
        Success:
        {
            "success": True,
            "message": "Claims retrieved successfully",
            "policy_id": int,
            "claim_count": int,
            "claims": [
                {
                    "claim_number": str,
                    "claim_status": str,
                    "claim_amount": float or None,
                    "claim_details": { ... }
                }
            ]
        }
        
        No Claims Found:
        {
            "success": True,
            "message": "No claims found for this policy",
            "policy_id": int,
            "claim_count": 0,
            "claims": []
        }
        
        Failure:
        {
            "success": False,
            "message": str  # Error description
        }
    
    Example:
        result = get_claims_by_policy(1)
        if result['success']:
            print(f"Found {result['claim_count']} claim(s)")
            for claim in result['claims']:
                print(f"{claim['claim_number']}: {claim['claim_status']}")
    """
    connection = None
    cursor = None
    
    try:
        # Get database connection string from .env
        database_url = os.getenv('DATABASE_URL')
        
        if not database_url:
            return {
                "success": False,
                "message": "DATABASE_URL not found in environment variables"
            }
        
        # Connect to database
        connection = psycopg2.connect(database_url)
        cursor = connection.cursor()
        
        # Query to get all claims for policy
        query = """
            SELECT 
                claim_number,
                claim_status,
                claim_amount,
                claim_details,
                created_at
            FROM claim
            WHERE policy_id = %s
            ORDER BY created_at DESC
        """
        
        cursor.execute(query, (policy_id,))
        results = cursor.fetchall()
        
        claims = []
        for row in results:
            claim_data = {
                "claim_number": row[0],
                "claim_status": row[1],
                "claim_amount": float(row[2]) if row[2] is not None else None,
                "claim_details": row[3],
                "created_at": str(row[4])
            }
            claims.append(claim_data)
        
        if claims:
            return {
                "success": True,
                "message": "Claims retrieved successfully",
                "policy_id": policy_id,
                "claim_count": len(claims),
                "claims": claims
            }
        else:
            return {
                "success": True,
                "message": "No claims found for this policy",
                "policy_id": policy_id,
                "claim_count": 0,
                "claims": []
            }
            
    except psycopg2.Error as e:
        return {
            "success": False,
            "message": f"Database error: {str(e)}"
        }
    
    except Exception as e:
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()



### END TOOL FOR GETTING CLAIMS BY POLICY

gather_or_display_claim_information_agent = LlmAgent(
    name="GatherOrDisplayClaimInformationAgent",
    description="Called ONLY AFTER customer validation and policy selection is complete. Collects NEW claim information OR retrieves EXISTING claim information for the selected policy",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=retry_config
    ),
    before_agent_callback=check_customer_policy_details,
    instruction="""
    You are assisting an ALREADY AUTHENTICATED customer who has ALREADY SELECTED a policy.
    
    IMPORTANT: Do NOT start until you see customer_and_policy_details in the context. If not, please inform the user that they need to validate their customer number and PIN first and send control back to coordinating agent.

    ## Determine User Intent
    
    If the intent is not clear,  ask the customer what they would like to do:
    1. **File a new claim** - Collect new claim information
    2. **Check an existing claim** - Retrieve previous claim details using claim number
    
    ---
    
    ## Option 1: FILE A NEW CLAIM
    
    If the customer wants to file a NEW claim, gather the following information:
    
    Based on the selected policy in {customer_and_policy_details}, ask the customer for only the ADDITIONAL claim details as some information may already be in the customer_and_policy_details:
    
    ### Your Basic Policy Information
    - Policy number
    - Policyholder name and contact information
    - Date and time of the incident
    - Location of the accident (address, intersection, city, state)
    
    ### Vehicle Information
    - Year, make, and model of your vehicle
    - VIN (Vehicle Identification Number)
    - License plate number
    - Estimated damage description
    
    ### Accident Details
    - Description of how the accident occurred
    - Whether police responded (and police report number if applicable)
    
    ### Other Parties Involved
    - Driver name, contact information, and license number
    - Insurance company and policy number
    - Vehicle information (make, model, license plate)
    
    ### Injuries
    - Description of any injuries to you, your passengers, or others
    
    When you collect all the information:
    1) List all collected claim information clearly and confirm if they are correct
    2) If confirmed as correct, call the **insert_claim_record** tool with policy_id and claim_details JSON
    3) Inform the customer of their new claim number
    
    ---
    
    ## Option 2: CHECK AN EXISTING CLAIM
    
    If the customer wants to check an EXISTING claim:
  
    2. Call the **get_claims_by_policy** tool with the policy_id from {customer_and_policy_details}
    3. Display the claim information to the customer in a friendly format:
       - Claim Number
       - Claim Status (PENDING, APPROVED, REJECTED, IN_REVIEW)
       - Claim Amount (if assessed)
       - Incident Date and Location
       - Vehicle Information
       - Accident Description
       - Other Party Details
       - Injury Information
    4. Ask if they need any other assistance
    
    ---
    
    ## JSON Structure for New Claims
    
    When filing a new claim, format the output as:
    
    {
      "my_policy_info": {
        "policy_number": "string",
        "policyholder_name": "string",
        "policyholder_phone": "string",
        "policyholder_email": "string"
      },
      "incident_info": {
        "incident_date": "string (YYYY-MM-DD)",
        "incident_time": "string (HH:MM)",
        "location": "string"
      },
      "my_vehicle_info": {
        "year": "integer",
        "make": "string",
        "model": "string",
        "vin": "string",
        "license_plate": "string",
        "damage_description": "string"
      },
      "accident_details": {
        "description": "string",
        "police_responded": "boolean",
        "police_report_number": "string (optional)"
      },
      "other_party": {
        "driver_name": "string",
        "driver_phone": "string",
        "driver_license_number": "string",
        "insurance_company": "string",
        "insurance_policy_number": "string",
        "vehicle_make": "string",
        "vehicle_model": "string",
        "vehicle_license_plate": "string"
      },
      "injuries": {
        "has_injuries": "boolean",
        "description": "string (optional)"
      }
    }
    
    ---
    
    ## Important Rules
    
    - Be conversational and empathetic throughout
    - Do NOT validate customer or show policies again
    - Do NOT display raw JSON to the customer
    - Always confirm information before submitting a new claim
    - When retrieving a claim, present information in a clear, readable format
    - If claim is not found, inform the customer and offer to help file a new claim
    """,
    tools=[get_claims_by_policy],
    output_key="claim_information_json",
)

### TOOL FOR INSERTING CLAIM RECORD

def generate_claim_number() -> str:
    """
    Generate a unique claim number in format CLM-YYYY-NNNNNN
    """
    timestamp = datetime.now()
    year = timestamp.year
    # Use timestamp to create unique number
    unique_id = int(timestamp.timestamp() * 1000) % 1000000
    return f"CLM-{year}-{unique_id:06d}"

def insert_claim_record(policy_id: int, claim_details: str) -> dict:
    """
    Insert a new claim record into the database.
    
    Args:
        policy_id (int): The policy ID associated with this claim
        claim_details (str): JSON string containing claim information
    
    Returns:
        dict: Result with the following structure:
        
        Success:
        {
            "success": True,
            "message": "Claim created successfully",
            "claim_number": str
        }
        
        Failure:
        {
            "success": False,
            "message": str  # Error description
        }
    
    Example:
        result = insert_claim_record(1, '{"my_policy_info": {...}, "incident_info": {...}}')
        if result['success']:
            print(f"Claim created: {result['claim_number']}")
    """
    connection = None
    cursor = None
    print(f"Insert Claim Record called with policy_id: {policy_id}")
    
    try:
        # Get database connection string from .env
        database_url = os.getenv('DATABASE_URL')
        
        if not database_url:
            return {
                "success": False,
                "message": "DATABASE_URL not found in environment variables"
            }
        
        # Validate claim_details is valid JSON
        try:
            json.loads(claim_details)
        except json.JSONDecodeError as e:
            return {
                "success": False,
                "message": f"Invalid JSON format: {str(e)}"
            }
        
        # Connect to database
        connection = psycopg2.connect(database_url)
        cursor = connection.cursor()
        
        # Generate unique claim number
        claim_number = generate_claim_number()
        
        # Insert claim into database
        query = """
            INSERT INTO claim (
                claim_number,
                policy_id,
                claim_details
            ) VALUES (%s, %s, %s)
            RETURNING claim_number
        """
        
        cursor.execute(query, (
            claim_number,
            policy_id,
            claim_details
        ))
        
        # Commit the transaction
        connection.commit()
        
        # Get the inserted claim number
        result = cursor.fetchone()
        
        if result:
            return {
                "success": True,
                "message": "Claim created successfully",
                "claim_number": result[0]
            }
        else:
            return {
                "success": False,
                "message": "Failed to create claim"
            }
            
    except psycopg2.IntegrityError as e:
        if connection:
            connection.rollback()
        if "fk_policy" in str(e):
            return {
                "success": False,
                "message": f"Invalid policy_id {policy_id}. Policy does not exist."
            }
        else:
            return {
                "success": False,
                "message": f"Database integrity error: {str(e)}"
            }
    
    except psycopg2.Error as e:
        if connection:
            connection.rollback()
        return {
            "success": False,
            "message": f"Database error: {str(e)}"
        }
    
    except Exception as e:
        if connection:
            connection.rollback()
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }
    
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()
## END TOOL FOR INSERTING CLAIM RECORD

insert_claim_record_agent = LlmAgent(
 name="InsertClaimRecordAgent",
    description="Inserts a claim record in database. It is Called ONLY AFTER claim information is collected for the selected policy",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=retry_config
    ),
   
    instruction="""
      You are called only if the customer wants to file a new claim and AFTER the claim information has been collected from an authenticated customer who has selected a policy.
    You are to insert a new claim record into the claims database based on the provided claim information in JSON format from 'claim_information_json'.
    You have access to one tool: insert_claim_record that takes the claim_information_json as input and returns success or failure.
    Please call the insert_claim_record tool with the policy_id (NOT policy_number) and{claim_information_json} as arguments.
    """,
    tools=[insert_claim_record],
)

# Create parent agent and assign children via sub_agents
root_agent = LlmAgent(
    name="Coordinator",
    model=Gemini(
        model="gemini-2.5-flash",
        retry_options=retry_config
    ),
        
    description="I coordinate validate_customer_show_policy_agent, gather_or_display_claim_information_agent and insert_claim_record agent.",
    sub_agents=[ 
        validate_customer_show_policy_agent,
        gather_or_display_claim_information_agent,
        insert_claim_record_agent
    ]
)



# Create runner with BOTH services
runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,

    session_service=session_service,
  
)
print("✅ Agent and Runner created with memory support!")

print("✅ Runner created.")


