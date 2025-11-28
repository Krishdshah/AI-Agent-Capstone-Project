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

# --- New Imports for Local Execution ---
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService

# --- Environment Setup ---
load_dotenv()

# Set up the Gemini model
try:
    model = adk.Model(
        provider="google",
        model="gemini-2.5-flash",
    )
except Exception as e:
    print(f"Error initializing model. Did you set your GOOGLE_API_KEY in .env? Error: {e}")
    model = "gemini-2.5-flash" 


# ==============================================================================
# STEP 1: DEFINE PYDANTIC SCHEMAS
# ==============================================================================

class RequisitionData(BaseModel):
    item: str = Field(description="The specific item being requested.")
    reason: str = Field(description="The business justification for the purchase.")
    quantity: int = Field(description="The number of units to purchase.")
    requesting_employee_id: str = Field(description="The ID of the employee, e.g., 'user-123'.", default="user-123")

class VendorOption(BaseModel):
    name: str = Field(description="The name of the vendor (e.g., 'Apple.com', 'CDW').")
    price: float = Field(description="The price of the item from this vendor.")
    url: str = Field(description="The URL to the product page or vendor site.")
    source: str = Field(description="Where this info came from (e.g., 'google_search', 'internal_db').")

class ApprovalRequest(BaseModel):
    manager_email: str = Field(description="The email address of the manager to send approval to.")
    item: str = Field(description="The item being requested.")
    options: List[VendorOption] = Field(description="The list of vendor options for the manager to review.")
    approval_task_id: str = Field(description="A simulated task ID for this approval.")

class PurchaseOrder(BaseModel):
    po_number: str = Field(description="The unique Purchase Order number.")
    item: str = Field(description="The item purchased.")
    vendor: str = Field(description="The vendor the item was purchased from.")
    status: str = Field(description="The current status of the PO (e.g., 'Pending Fulfillment').")
    price: float = Field(description="The final price of the purchase.")


# ==============================================================================
# STEP 2: DEFINE CUSTOM TOOLS
# ==============================================================================

@adk.tool
async def get_manager_and_budget(employee_id: str) -> dict:
    """Simulates calling an HR database to find an employee's manager."""
    print(f"\n[System] Querying HR DB for employee '{employee_id}'...")
    return {"manager_email": "manager@example.com", "department_budget": 5000.00}

@adk.tool
async def query_internal_vendors(item_name: str) -> List[VendorOption]:
    """Simulates querying BigQuery for pre-approved vendors."""
    print(f"\n[System] Querying BigQuery for approved vendors for '{item_name}'...")
    if "macbook" in item_name.lower() or "laptop" in item_name.lower():
        return [
            VendorOption(
                name="Corporate Vendor 'CDW'",
                price=2250.00,
                url="https-portal.cdw.com/contract-kds-123",
                source="internal_db"
            )
        ]
    return []

@adk.tool
async def send_approval_request(manager_email: str, item: str, options_summary: str) -> dict:
    """Simulates sending an approval email."""
    task_id = f"task-{random.randint(1000, 9999)}"
    print(f"\n[System] 📧 SENDING APPROVAL EMAIL TO: {manager_email}")
    print(f"[System] Subject: Approval Required for {item}")
    print(f"[System] Body: Please review these options:\n{options_summary}")
    print(f"[System] Link: https://procure.example.com/approve?task={task_id}\n")
    return {"status": "sent", "approval_task_id": task_id}

@adk.tool
async def create_purchase_order(item: str, vendor: str, price: float) -> PurchaseOrder:
    """Simulates creating a PO in SAP/Oracle."""
    print(f"\n[System] 🛒 CREATING PURCHASE ORDER for '{item}' from '{vendor}'...")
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

RequisitionAgent = LlmAgent(
    model=model,
    name="RequisitionAgent",
    description="Structures a user's natural language request into a formal RequisitionData JSON.",
    instruction="Extract item, quantity, and reason. Use 'user-123' as default ID. Output RequisitionData.",
    output_schema=RequisitionData,
)

VendorSearchAgent = LlmAgent(
    model=model,
    name="VendorSearchAgent",
    description="Finds vendor options for a given item.",
    instruction=(
        "Find 2-3 vendor options. Use 'google_search' for 2 public options. "
        "Use 'query_internal_vendors' for internal options. Return List[VendorOption]."
    ),
    tools=[google_search, query_internal_vendors],
    output_schema=List[VendorOption],
)

ApprovalAgent = LlmAgent(
    model=model,
    name="ApprovalAgent",
    description="Sends approval request to manager.",
    instruction=(
        "1. Call 'get_manager_and_budget'. 2. Call 'send_approval_request' with the manager's email and option summary. "
        "Output ApprovalRequest."
    ),
    tools=[get_manager_and_budget, send_approval_request],
    output_schema=ApprovalRequest,
)

PurchaseAgent = LlmAgent(
    model=model,
    name="PurchaseAgent",
    description="Creates a formal Purchase Order (PO).",
    instruction="Call 'create_purchase_order' with the approved details. Output PurchaseOrder.",
    tools=[create_purchase_order],
    output_schema=PurchaseOrder,
)


# ==============================================================================
# STEP 4: DEFINE ROOT ORCHESTRATOR
# ==============================================================================

procurement_toolset = ToolSet()
procurement_toolset.add_agent(RequisitionAgent)
procurement_toolset.add_agent(VendorSearchAgent)
procurement_toolset.add_agent(ApprovalAgent)
procurement_toolset.add_agent(PurchaseAgent)
procurement_toolset.add_tool(google_search)

root_agent = LlmAgent(
    model=model,
    name="KDS_Procurement_Hub",
    toolset=procurement_toolset,
    instruction=(
        "You are KDS_Procurement_Hub. Manage the procurement workflow. "
        "Step 1: Greet & get request -> call RequisitionAgent. "
        "Step 2: Research -> call VendorSearchAgent. "
        "Step 3: Approval -> call ApprovalAgent. SUMMARIZE options and STOP. Ask user for approval. "
        "Step 4: Purchase -> Once user approves specific option, call PurchaseAgent. "
        "Step 5: Confirm PO number."
    ),
)

# ==============================================================================
# STEP 5: MAIN EXECUTION LOOP
# ==============================================================================

async def main():
    print("\n" + "="*60)
    print("🚀 ENTERPRISE AGENT STARTED: KDS_Procurement_Hub")
    print("Project Watermark: kds-v1")
    print("Type 'exit' or 'quit' to stop.")
    print("="*60 + "\n")

    # Initialize Runner
    runner = Runner(agent=root_agent, session_service=InMemorySessionService())
    session_id = "session-001"
    
    # Simple Chat Loop
    while True:
        try:
            user_input = input("\n👤 YOU: ")
            if user_input.lower() in ["exit", "quit"]:
                print("Goodbye!")
                break
            
            print("🤖 AGENT: (Thinking...)\n")
            
            # Use the runner to execute the agent
            async for event in runner.run_async(user_input, session_id=session_id):
                # We print the final text response from the agent
                # (You can also inspect 'event' to see tool calls in real-time if desired)
                pass
            
            # The runner maintains history in the session service. 
            # We access the last message to print it.
            history = await runner.session_service.get_history(session_id)
            if history:
                last_msg = history[-1]
                if last_msg.role == "model":
                     print(f"🤖 AGENT: {last_msg.content}")

        except Exception as e:
            print(f"❌ Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())