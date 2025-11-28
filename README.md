Enterprise Procure-to-Pay AI Agent

This is a multi-agent AI system built with the Google Agent Development Kit (ADK) to automate a corporate Procure-to-Pay (P2P) workflow.

This project demonstrates the "Orchestrator-Specialist" pattern, where a main orchestrator agent manages a team of specialist sub-agents, each responsible for one step of the business process.

Architecture

The system is built around a central orchestrator (KDS_Procurement_Hub) that coordinates a team of four specialist agents.

KDS_Procurement_Hub (Root Orchestrator):

Job: The "Project Manager." It greets the user, understands the overall goal, and calls the specialist agents in the correct order. It maintains the state of the entire procurement process.

Pattern: LlmAgent

RequisitionAgent (Specialist):

Job: The "Intake Specialist." Takes a user's natural language request (e.g., "I need a new laptop for my designer") and structures it into a formal RequisitionData JSON object.

Output: RequisitionData(item, quantity, reason)

VendorSearchAgent (Specialist):

Job: The "Researcher." Takes the structured RequisitionData and uses its tools to find vendor options.

Tools:

Google Search (built-in): Finds public-facing vendor prices.

query_internal_vendors (custom mock): Simulates a BigQuery lookup for pre-approved corporate vendors.

Output: list[VendorOption(name, price, url, source)]

ApprovalAgent (Specialist):

Job: The "Administrator." Takes the list of vendor options, finds the user's manager (from a mock DB), and sends a formatted approval request (to the console).

Tools:

get_manager_and_budget (custom mock): Simulates finding a manager's email.

send_approval_request (custom mock): Simulates sending an email via an API (like SendGrid or Gmail).

Output: ApprovalRequest(manager_email, item, options)

PurchaseAgent (Specialist):

Job: The "Executor." This agent is called after the user (human-in-the-loop) provides approval. It takes the approved vendor details and "places the order."

Tools:

create_purchase_order (custom mock): Simulates making an API call to an ERP system like SAP, Oracle, or Coupa.

Output: PurchaseOrder(po_number, status)

File Structure

For simplicity in this environment, all Python code (agents, tools, schemas) is contained within the single app.py file. In a larger production repo, you would split these into separate directories:

/
├── app.py              # <-- All Python code is in here
├── README.md           # <-- You are here
├── requirements.txt    # <-- Python dependencies
└── .env.example        # <-- API Key template


Setup & Installation

Install Dependencies:

pip install -r requirements.txt


Create Environment File:

Rename .env.example to .env.

Open the .env file and add your GOOGLE_API_KEY. Get one from Google AI Studio.

GOOGLE_API_KEY="YOUR_API_KEY_HERE"


How to Run

Serve the Agent:
Run the ADK server from your terminal. This command points to the app.py file (app) and tells it to serve the root_agent variable.

adk serve -p app:root_agent


Chat with your Agent:
Once the server is running, open a new terminal window and use the adk chat command to interact with your agent.

adk chat


Example Conversation:

You:

Hello, I need to order a new M4 MacBook Pro for our new marketing hire.

Agent (KDS_Procurement_Hub):

(The agent will now call the RequisitionAgent to structure this, then the VendorSearchAgent to find options, and finally the ApprovalAgent to send the request. You will see this in the logs.)

...

OK, I have processed your request.

I found 3 options:

[Public] A.com: $2499.00

[Public] B.com: $2495.00

[Internal] Corporate Vendor 'CDW': $2250.00 (Contract #KDS-123)

I have simulated sending an approval request to your manager (manager@example.com) with these options.

Please confirm which option is approved (e.g., "Option 3 is approved") so I can place the purchase order.

You:

Option 3 is approved. Please proceed.

Agent (KDS_Procurement_Hub):

(The agent will now call the PurchaseAgent.)

...

Great. I have successfully placed the purchase order for the 'M4 MacBook Pro' from 'Corporate Vendor CDW' for $2250.00.

Your Purchase Order (PO) number is: PO-KDS-987654
The status is 'Pending Fulfillment'.

Is there anything else I can help you with?