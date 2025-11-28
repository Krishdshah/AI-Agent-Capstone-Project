Enterprise Procure-to-Pay AI Agent

This is a multi-agent AI system built with the Google Agent Development Kit (ADK) to automate a corporate Procure-to-Pay (P2P) workflow.

This project demonstrates the "Orchestrator-Specialist" pattern, where a main orchestrator agent manages a team of specialist sub-agents, each responsible for one step of the business process.

Architecture

The system is built around a central orchestrator (KDS_Procurement_Hub) that coordinates a team of four specialist agents.

KDS_Procurement_Hub (Root Orchestrator): The "Project Manager."

RequisitionAgent (Specialist): Structures the request.

VendorSearchAgent (Specialist): Finds vendor options (Public + Internal).

ApprovalAgent (Specialist): Simulates sending approval emails.

PurchaseAgent (Specialist): Executes the purchase order.

File Structure

/
├── app.py              # <-- All Python code (Agents + Runner)
├── README.md           # <-- Documentation
├── requirements.txt    # <-- Python dependencies
└── .env.example        # <-- API Key template


Setup & Installation

Install Dependencies:

pip install -r requirements.txt


Configure API Key:

Rename .env.example to .env.

Add your Google API Key inside: GOOGLE_API_KEY="AIzaSy..."

How to Run

Since we added a custom runner to the script, you can run the agent directly with Python:

python app.py


Example Usage:

Start the script.

You: "I need to order a new MacBook Pro for a new hire."

Agent: Will search for vendors and ask for approval.

You: "Option 3 is approved."

Agent: Will generate the Purchase Order.