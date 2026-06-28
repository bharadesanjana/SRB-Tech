"""
Demonstration of Google Agent Development Kit (ADK) agent collaboration.

This script executes a multi-agent scenario using the ADK Runner:
1. The Orchestrator delegates stock checks to the Inventory Agent.
2. The Orchestrator delegates promotion creation to the Marketing Agent.
"""

import sys
import asyncio
from pathlib import Path

# Add backend directory to path
sys.path.insert(0, str(Path(__file__).parent.resolve()))

from dotenv import load_dotenv
load_dotenv()

from google.adk import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types

from agents.orchestrator_agent import dispatch
from services.gemini_service import is_available
from config.database import connect_to_mongo, close_mongo_connection


def safe_print(text: str):
    """Prints text safely encoding to ASCII and ignoring non-ASCII characters to prevent Windows console errors."""
    print(text.encode('ascii', 'ignore').decode('ascii'))


async def run_scenario():
    safe_print("=" * 60)
    safe_print("Google ADK Multi-Agent Collaboration Demo")
    safe_print("=" * 60)

    if not is_available():
        print("Gemini API is not available. Please configure GEMINI_API_KEY in .env")
        return

    # Initialize Database Connection
    await connect_to_mongo()

    # Scenario 1: Manager asks about low stock (routed to Inventory Agent)
    safe_print("\n[User]: Which products have low stock?")
    result1 = await dispatch("Which products have low stock?", [])
    safe_print(f"\n[SRB Tech Multi-Agent Response (handled by {result1['agent_used']})]:\n{result1['response']}")

    # Scenario 2: Manager asks for Instagram marketing content for a product
    safe_print("\n" + "-" * 50)
    safe_print("[User]: Generate an Instagram caption for Cotton T-Shirt")
    result2 = await dispatch("Generate an Instagram caption for Cotton T-Shirt", [])
    safe_print(f"\n[SRB Tech Multi-Agent Response (handled by {result2['agent_used']})]:\n{result2['response']}")
    
    safe_print("\n" + "=" * 60)
    safe_print("Collaboration Demo Completed Successfully!")
    safe_print("=" * 60)

    # Close Database Connection
    await close_mongo_connection()




if __name__ == "__main__":
    asyncio.run(run_scenario())
