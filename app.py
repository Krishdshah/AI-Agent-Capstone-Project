import os
import asyncio
import random
from dotenv import load_dotenv
from typing import List, Optional

# K.R.I.S.H. Engine (Knowledgeable Requisition & Integrated Sourcing Hub)
# Project Watermark ID: kds-v1

from pydantic import BaseModel, Field

import google.adk.agents as adk
from google.adk.tools import google_search
from google.adk.agents import LlmAgent, ToolSet

# --- Environment Setup ---
# Load API keys and other environment variables
load_dotenv()

# Set up the Gemini model
# This will use the GOOGLE_API_KEY from your .env file
try:
    model = adk.Model(
        provider="google",
        model="gemini-2.5-flash",
    )
except Exception as e:
    print(f"Error initializing model. Did you set your GOOGLE_API_KEY in .env? Error: {e}")
    # Fallback to a non-existent model to allow file to load, but it will fail on run.
    model = "gemini-2.5-flash" 


# ==============================================================================
# STEP 1: DEFINE PYDANTIC SCHEMAS (DATA STRUCTURES)
# ==============================================================================
# These models define the structured data that agents will pass to each other.

class RequisitionData(BaseModel):
    """Structured data for a new procurement request."""
    item: str = Field(description="The specific item being requested.")
    reason: str = Field(description="The business justification for the purchase.")
    quantity: int = Field(description="The number of units to purchase.")
    requesting_employee_id: str = Field(description="The ID of the employee, e.g., 'user-123'.", default="user-123")

class VendorOption(BaseModel):
    """Structured data for a single vendor option."""
    name: str = Field(description="The name of the vendor (e.g., 'Apple.com', 'CDW').")
    price: float = Field(description="The price of the item from this vendor.")
    url: str = Field(description="The URL to the product page or vendor site.")
    source: str = Field(description="Where this info came from (e.g., 'google_search', 'internal_db').")

class ApprovalRequest(BaseModel):
    """Structured data for a manager approval request."""
    manager_email: str = Field(description="The email address of the manager to send approval to.")
    item: str = Field(description="The item being requested.")
    options: List[VendorOption] = Field(description="The list of vendor options for the manager to review.")
    approval_task_id: str = Field(description="A simulated task ID for this approval.")

class PurchaseOrder(BaseModel):
    """Structured data for the final, created Purchase Order."""
    po_number: str = Field(description="The unique Purchase Order number.")
    item: str = Field(description="The item purchased.")
    vendor: str = Field(description="The vendor the item was purchased from.")
    status: str = Field(description="The current status of the PO (e.g., 'Pending Fulfillment').")
    price: float = Field(description="The final price of the purchase.")


# ==============================================================================
# STEP 2: DEFINE CUSTOM TOOLS (SIMULATED ENTERPRISE SYSTEMS)
# ==============================================================================
# These are mock functions that simulate calling real enterprise APIs (Databases, Email, ERP).

# --- (Simulated Tools Module: tools/db_tools.py) ---
@adk.tool
async def get_manager_and_budget(employee_id: str) -> dict:
    """
    Simulates calling an internal HR database (like Workday)
    to find an employee's manager and department budget.
    """
    print(f"--- TOOL CALL: get_manager_and_budget(employee_id='{employee_id}') ---")
    # In a real app, you'd query a database:
    # db_result = await db.query("SELECT manager_email, budget FROM users WHERE id = :id", id=employee_id)
    mock_data = {
        "manager_email": "manager@example.com",
        "department_budget": 5000.00
    }
    return mock_data

# --- (Simulated Tools Module: tools/bigquery_tools.py) ---
@adk.tool
async def query_internal_vendors(item_name: str) -> List[VendorOption]:
    """
    Simulates querying a BigQuery data warehouse for pre-approved corporate vendors.
    """
    print(f"--- TOOL CALL: query_internal_vendors(item_name='{item_name}') ---")
    # In a real app, you'd use the BigQuery client:
    # bq_client = bigquery.Client(project=os.environ.get("GCP_PROJECT_ID"))
    # query = f"SELECT vendor_name, price, contract_url FROM internal_vendors WHERE item LIKE '%{item_name}%'"
    # query_job = bq_client.query(query)
    # results = query_job.result()
    
    # For this demo, we return mock data
    if "macbook" in item_name.lower():
        return [
            VendorOption(
                name="Corporate Vendor 'CDW'",
                price=2250.00,
                url="https-portal.cdw.com/contract-kds-123",
                source="internal_db"
            )
        ]
    return []

# --- (Simulated Tools Module: tools/email_tools.py) ---
@adk.tool
async def send_approval_request(manager_email: str, item: str, options_summary: str) -> dict:
    """
    Simulates sending an approval request email via an API (like SendGrid or Gmail).
    Generates a fake approval URL for the demo.
    """
    print(f"--- TOOL CALL: send_approval_request(manager_email='{manager_email}') ---")
    
    # In a real app, you'd use an email client:
    # email_client.send(
    #   to=manager_email,
    #   subject=f"Approval Required: {item}",
    #   body=f"Please review these options: {options_summary}"
    # )
    
    task_id = f"task-{random.randint(1000, 9999)}"
    print(f"--- SIMULATED EMAIL SENT to {manager_email} ---")
    print(f"--- Subject: Approval Required: {item} ---")
    print(f"--- Body: Please review options: {options_summary} ---")
    print(f"--- Mock Approval URL: https://procure.example.com/approve?task={task_id} ---")
    
    return {"status": "sent", "approval_task_id": task_id}

# --- (Simulated Tools Module: tools/procurement_api_tools.py) ---
@adk.tool
async def create_purchase_order(item: str, vendor: str, price: float) -> PurchaseOrder:
    """
    Simulates making an API call to an ERP system (like SAP, Oracle, Coupa)
    to create a new Purchase Order (PO).
    """
    print(f"--- TOOL CALL: create_purchase_order(item='{item}', vendor='{vendor}', price={price}) ---")
    
    # In a real app, you'd make a POST request:
    # po_data = {"item": item, "vendor": vendor, "price": price}
    # response = await http_client.post("https://api.sap.com/v1/purchase_orders", json=po_data)
    
    # For this demo, we return a mock PO object
    po_number = f"PO-KDS-{random.randint(900000, 999999)}"
    return PurchaseOrder(
        po_number=po_number,
        item=item,
        vendor=vendor,
        price=price,
        status="Pending Fulfillment"
    )

# ==============================================================================
# STEP 3: DEFINE SPECIALIST AGENTS
# ==============================================================================
# Each agent is an LlmAgent with a specific job, defined by its instructions
# and the set of tools it's allowed to use.

# --- (Specialist Agent: RequisitionAgent) ---
RequisitionAgent = LlmAgent(
    model=model,
    name="RequisitionAgent",
    description="Structures a user's natural language request into a formal RequisitionData JSON.",
    instruction=(
        "You are an intake specialist. A user will give you a natural language request. "
        "Your job is to extract the item, quantity, and reason for the request. "
        "Use 'user-123' as the default employee ID. "
        "You MUST output a valid RequisitionData JSON object."
    ),
    output_schema=RequisitionData,
)

# --- (Specialist Agent: VendorSearchAgent) ---
VendorSearchAgent = LlmAgent(
    model=model,
    name="VendorSearchAgent",
    description="Finds vendor options for a given item using web search and internal databases.",
    instruction=(
        "You are a research specialist. You will be given a structured RequisitionData object. "
        "Your job is to find 2-3 vendor options for the requested item. "
        "You MUST use the 'google_search' tool to find 2 public options. "
        "You MUST use the 'query_internal_vendors' tool to find pre-approved options. "
        "Compile all findings into a list of VendorOption JSON objects."
    ),
    tools=[google_search, query_internal_vendors],
    output_schema=List[VendorOption],
)

# --- (Specialist Agent: ApprovalAgent) ---
ApprovalAgent = LlmAgent(
    model=model,
    name="ApprovalAgent",
    description="Sends a formatted approval request to the user's manager.",
    instruction=(
        "You are an administrative specialist. You will receive the employee ID and a list of VendorOptions. "
        "1. First, you MUST call 'get_manager_and_budget' with the employee ID to find the manager's email. "
        "2. Then, you MUST call 'send_approval_request' to send the email. "
        "   You must pass the manager's email, the item name, and a summary of the options to this tool. "
        "Your final output MUST be the ApprovalRequest JSON object."
    ),
    tools=[get_manager_and_budget, send_approval_request],
    output_schema=ApprovalRequest,
)

# --- (Specialist Agent: PurchaseAgent) ---
PurchaseAgent = LlmAgent(
    model=model,
    name="PurchaseAgent",
    description="Creates a formal Purchase Order (PO) in the procurement system.",
    instruction=(
        "You are an execution specialist. You will be given the details of an *approved* item, vendor, and price. "
        "Your *only* job is to call the 'create_purchase_order' tool with this information. "
        "Your final output MUST be the resulting PurchaseOrder JSON object."
    ),
    tools=[create_purchase_order],
    output_schema=PurchaseOrder,
)


# ==============================================================================
# STEP 4: DEFINE THE ROOT ORCHESTRATOR AGENT
# ==============================================================================
# This is the "Project Manager" agent. Its tools are the *other agents*.
# This is the "Orchestrator-Specialist" pattern.

# First, create a ToolSet and add all the specialist agents to it.
# The orchestrator will call these agents just like it calls regular tools.
procurement_toolset = ToolSet()
procurement_toolset.add_agent(RequisitionAgent)
procurement_toolset.add_agent(VendorSearchAgent)
procurement_toolset.add_agent(ApprovalAgent)
procurement_toolset.add_agent(PurchaseAgent)

# Add any regular tools the orchestrator might need (e.g., search)
procurement_toolset.add_tool(google_search)


# --- (Root Orchestrator Agent: KDS_Procurement_Hub) ---
root_agent = LlmAgent(
    model=model,
    name="KDS_Procurement_Hub",
    description="The main orchestrator for the Procure-to-Pay workflow.",
    toolset=procurement_toolset,
    instruction=(
        "You are a helpful and efficient AI Procurement Orchestrator. "
        "Your name is KDS_Procurement_Hub. "
        "Your job is to manage a multi-step procurement workflow by coordinating a team of specialist agents. "
        "You MUST follow this exact sequence: "
        
        "**Step 1: Greet & Intake**"
        " - Greet the user and ask for their request. "
        " - Once they provide it, call the `RequisitionAgent` to structure their request. "
        
        "**Step 2: Research & Vendor Search**"
        " - Take the structured `RequisitionData` from Step 1. "
        " - Call the `VendorSearchAgent` to get a list of `VendorOption`s. "
        
        "**Step 3: Approval Process**"
        " - Take the `RequisitionData` and the `list[VendorOption]`s. "
        " - Call the `ApprovalAgent` to send the approval request to the manager. "
        " - **CRITICAL:** After this, you MUST summarize the options and the simulated approval for the user. "
        " - You MUST then **STOP** and **WAIT** for the user to provide a human-in-the-loop (HITL) approval. "
        " - Ask them: 'Please confirm which option is approved so I can place the purchase order.' "

        "**Step 4: Purchase (After HITL)**"
        " - Once the user confirms which option is approved (e.g., 'Option 3 is approved' or 'Please buy the CDW one')... "
        " - ...extract the `item`, `vendor`, and `price` for that approved option. "
        " - Call the `PurchaseAgent` with these three pieces of information. "
        
        "**Step 5: Final Confirmation**"
        " - Take the final `PurchaseOrder` object from Step 4. "
        " - Present the PO number and status to the user to confirm the process is complete. "
        
        "**General Rules:**"
        " - Be polite and clear at every step. "
        " - Explain what you are doing as you move between steps (e.g., 'OK, I am now searching for vendors...')."
    ),
)