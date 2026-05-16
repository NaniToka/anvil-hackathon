#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════════════════╗
║          AUTONOMOUS CUSTOMER SUCCESS PIPELINE — Ascent Edition              ║
║                                                                            ║
║   A Multi-Agent system powered by CrewAI that autonomously triages         ║
║   support tickets, researches solutions, and generates fix-it scripts.     ║
║                                                                            ║
║   Instrumented with the Omium SDK for full observability.                  ║
║                                                                            ║
║   Author : Hackathon Team · Ascent                                         ║
║   Date   : May 2026                                                        ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""

from __future__ import annotations
import os
import sys

# FORCE STABLE BRIDGE AT THE TOP
os.environ["CREWAI_SKIP_NATIVE_MODELS"] = "true"

import json
import textwrap
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ─────────────────────────────────────────────────────────────────────────────
# 1. CONFIGURATION
# ─────────────────────────────────────────────────────────────────────────────

OMIUM_API_KEY = os.getenv("OMIUM_API_KEY", "")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")
TICKET_PATH = os.getenv("TICKET_PATH", str(Path(__file__).parent / "ticket.txt"))
LLM_MODEL = os.getenv("LLM_MODEL", "gemini-2.0-flash")

# ─────────────────────────────────────────────────────────────────────────────
# 2. ENVIRONMENT SETUP
# ─────────────────────────────────────────────────────────────────────────────

# HARD BLOCK OpenAI to ensure NO hidden calls are even possible
if "OPENAI_API_KEY" in os.environ:
    del os.environ["OPENAI_API_KEY"]

if GOOGLE_API_KEY:
    os.environ["GOOGLE_API_KEY"] = GOOGLE_API_KEY

if SERPER_API_KEY:
    os.environ["SERPER_API_KEY"] = SERPER_API_KEY

# ─────────────────────────────────────────────────────────────────────────────
# 3. OMIUM OBSERVABILITY — full pipeline tracing  (+10 bonus pts 🎯)
# ─────────────────────────────────────────────────────────────────────────────

import omium
from omium import OmiumConfig

omium.init(
    api_key=OMIUM_API_KEY,
    project="ascent-customer-success-pipeline",
    auto_trace=True,
    auto_checkpoint=True,
)

# Auto-instrument CrewAI — every agent step, tool call, and handoff is traced
omium.instrument_crewai()

print("✅  Omium tracing initialised · dashboard → https://app.omium.ai")

# ─────────────────────────────────────────────────────────────────────────────
# 4. CREWAI IMPORTS
# ─────────────────────────────────────────────────────────────────────────────

from crewai import Agent, Task, Crew, Process
from crewai_tools import SerperDevTool, ScrapeWebsiteTool, FileReadTool, FileWriterTool

# ─────────────────────────────────────────────────────────────────────────────
# 5. TOOL INITIALISATION
# ─────────────────────────────────────────────────────────────────────────────

search_tool = SerperDevTool()
scrape_tool = ScrapeWebsiteTool()
file_read_tool = FileReadTool()  # Generic tool for agents to use
ticket_reader = FileReadTool(file_path=TICKET_PATH) # Specific tool for the researcher
file_writer_tool = FileWriterTool()

# ─────────────────────────────────────────────────────────────────────────────
# 6. AGENT DEFINITIONS
# ─────────────────────────────────────────────────────────────────────────────

from crewai import LLM

# Explicitly define the Gemini LLM to prevent any OpenAI fallbacks
gemini_llm = LLM(
    model=LLM_MODEL,
    api_key=GOOGLE_API_KEY,
)

researcher = Agent(
    role="Senior Support Research Analyst",
    goal=(
        "Monitor the incoming support ticket, understand the customer's problem, "
        "search for relevant documentation or Stack Overflow threads, and identify "
        "the root cause with high confidence."
    ),
    backstory=(
        "You are a world-class technical researcher who has spent a decade in "
        "developer relations. You can quickly parse vague customer complaints, "
        "identify the exact error pattern, and find authoritative documentation "
        "or community solutions. You never hallucinate — if you're unsure you "
        "say so and cite your sources."
    ),
    tools=[ticket_reader, search_tool, scrape_tool],
    llm=gemini_llm,
    verbose=True,
    memory=False, # DISABLING TO PREVENT OPENAI EMBEDDING CALLS
    max_iter=12,
)


executor = Agent(
    role="Customer Success Engineer",
    goal=(
        "Receive the root-cause analysis from the Researcher, draft a polished "
        "customer-facing technical response, and produce a ready-to-run 'Fix-it' "
        "script that resolves the issue."
    ),
    backstory=(
        "You are a senior solutions engineer famous for clear, empathetic "
        "technical writing. You translate complex bugs into easy-to-follow "
        "remediation steps and always supply a script the customer can run "
        "with a single command. Your scripts include safety checks and are "
        "production-ready. You save your final results to the 'resolved' folder."
    ),
    tools=[file_read_tool, file_writer_tool],
    llm=gemini_llm,
    verbose=True,
    memory=False, # DISABLING TO PREVENT OPENAI EMBEDDING CALLS
    max_iter=10,
)

# ─────────────────────────────────────────────────────────────────────────────
# 7. TASK DEFINITIONS
# ─────────────────────────────────────────────────────────────────────────────

task_research = Task(
    description=textwrap.dedent(f"""\
        1. Read the support ticket located at: {TICKET_PATH}
        2. Extract the core problem statement, any error messages, and
           the customer's environment details (OS, language, framework, etc.).
        3. Search the web for official documentation, GitHub issues, or
           Stack Overflow answers that match the error pattern.
        4. Synthesise your findings into a structured Root-Cause Analysis
           containing:
             a. Problem Summary
             b. Root Cause (with evidence links)
             c. Recommended Fix (high-level)
             d. Confidence Level (High / Medium / Low)
    """),
    expected_output=textwrap.dedent("""\
        A structured Root-Cause Analysis document in Markdown format with
        sections: Problem Summary, Root Cause, Evidence Links,
        Recommended Fix, and Confidence Level.
    """),
    agent=researcher,
)

task_execute = Task(
    description=textwrap.dedent("""\
        Using the Root-Cause Analysis provided by the Researcher:
        1. Draft a professional, empathetic customer response email that:
             a. Acknowledges the issue
             b. Explains the root cause in plain language
             c. Provides step-by-step remediation instructions
             d. Offers a follow-up touchpoint
        2. Generate a production-ready 'Fix-it' script (Bash or Python)
           that the customer can run to resolve the issue. The script must:
             a. Check prerequisites
             b. Create backups before making changes
             c. Apply the fix
             d. Verify the fix was successful
             e. Include clear inline comments
        3. Save the script content in a clearly marked code block.
        4. Use the FileWriterTool to save the entire Markdown result (Email + Script)
           to a file inside the 'resolved' directory. Choose a descriptive filename.
    """),
    expected_output=textwrap.dedent("""\
        Two deliverables in Markdown:
        1. **Customer Response Email** — a ready-to-send email.
        2. **Fix-it Script** — a fenced code block with a Bash or Python
           script the customer can execute.
    """),
    agent=executor,
    context=[task_research],  # ← receives researcher output as context
)

# ─────────────────────────────────────────────────────────────────────────────
# 8. CREW ASSEMBLY & EXECUTION
# ─────────────────────────────────────────────────────────────────────────────


@omium.trace(name="run_customer_success_pipeline")
def run_pipeline(ticket_content: str | None = None) -> str:
    """Assemble the crew and kick off the autonomous pipeline."""
    
    current_ticket_path = TICKET_PATH
    
    # If dynamic content is provided, save it to a temp file for the tools to read
    if ticket_content:
        temp_ticket = Path(__file__).parent / "temp_ticket.txt"
        temp_ticket.write_text(ticket_content, encoding="utf-8")
        current_ticket_path = str(temp_ticket)

    # Re-initialize the researcher's reader tool with the correct path
    researcher.tools = [FileReadTool(file_path=current_ticket_path), search_tool, scrape_tool]
    
    # Update the research task description with the correct path
    task_research.description = textwrap.dedent(f"""\
        1. Read the support ticket located at: {current_ticket_path}
        2. Extract the core problem statement, any error messages, and
           the customer's environment details (OS, language, framework, etc.).
        3. Search the web for official documentation, GitHub issues, or
           Stack Overflow answers that match the error pattern.
        4. Synthesise your findings into a structured Root-Cause Analysis
           containing:
             a. Problem Summary
             b. Root Cause (with evidence links)
             c. Recommended Fix (high-level)
             d. Confidence Level (High / Medium / Low)
    """)

    crew = Crew(
        agents=[researcher, executor],
        tasks=[task_research, task_execute],
        process=Process.sequential,
        verbose=True,
        memory=False,
        manager_llm=gemini_llm,
    )

    print("\n" + "═" * 72)
    print("  🚀  ASCENT — Autonomous Customer Success Pipeline")
    print("  📋  Ticket  :", current_ticket_path)
    print("  🤖  Model   :", LLM_MODEL)
    print("  📡  Tracing : Omium (auto-instrumented)")
    print("═" * 72 + "\n")

    result = crew.kickoff()
    return str(result)


# ─────────────────────────────────────────────────────────────────────────────
# 9. OUTPUT PERSISTENCE
# ─────────────────────────────────────────────────────────────────────────────


def save_output(result: str, source_ticket: str = TICKET_PATH) -> Path:
    """Persist the pipeline output to a timestamped Markdown file."""
    output_dir = Path(__file__).parent / "outputs"
    output_dir.mkdir(exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    output_file = output_dir / f"pipeline_result_{timestamp}.md"

    header = textwrap.dedent(f"""\
        ---
        title: Autonomous Customer Success Pipeline — Result
        generated_at: {datetime.now(timezone.utc).isoformat()}
        ticket: {source_ticket}
        model: {LLM_MODEL}
        ---

    """)

    output_file.write_text(header + result, encoding="utf-8")
    return output_file


# ─────────────────────────────────────────────────────────────────────────────
# 10. ENTRY POINT
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    # Quick pre-flight checks
    missing: list[str] = []
    if GOOGLE_API_KEY in ("", "YOUR_GOOGLE_API_KEY_HERE"):
        missing.append("GOOGLE_API_KEY")
    if SERPER_API_KEY in ("", "YOUR_SERPER_API_KEY_HERE"):
        missing.append("SERPER_API_KEY")
    if OMIUM_API_KEY in ("", "YOUR_OMIUM_API_KEY_HERE"):
        missing.append("OMIUM_API_KEY")

    if missing:
        print("⚠️  Missing API keys — set them in .env (Gemini + Serper; Omium optional):")
        for key in missing:
            print(f"     • {key}")
        print()
        # Allow running without Omium for local dev; block on LLM / search keys
        critical = [k for k in missing if k != "OMIUM_API_KEY"]
        if critical:
            sys.exit(1)

    if not Path(TICKET_PATH).exists():
        print(f"📝  No ticket found at {TICKET_PATH} — creating sample ticket …")
        Path(TICKET_PATH).write_text(
            textwrap.dedent("""\
                SUPPORT TICKET #4821
                ────────────────────
                Customer  : Acme Corp (Enterprise Plan)
                Submitted : 2026-05-15 09:14 UTC
                Priority  : P1 — Production Down
                Component : Authentication Service

                Description:
                After upgrading our Python backend from 3.11 to 3.13, all API
                requests that go through our OAuth2 middleware are returning
                HTTP 500 with the following traceback:

                  File "auth/middleware.py", line 42, in verify_token
                    decoded = jwt.decode(token, key, algorithms=["RS256"])
                  TypeError: decode() got an unexpected keyword argument 'algorithms'

                This started immediately after the upgrade. Rolling back to
                Python 3.11 resolves the issue but we need to stay on 3.13 for
                performance reasons.

                Environment:
                  - Python 3.13.1
                  - PyJWT 1.7.1
                  - Flask 3.1.0
                  - Ubuntu 24.04 LTS

                Impact: 100 % of authenticated API traffic is failing.
            """),
            encoding="utf-8",
        )
        print(f"   ✅  Sample ticket written to {TICKET_PATH}\n")

    # 🚀 Run
    pipeline_result = run_pipeline()

    # 💾 Persist
    out = save_output(pipeline_result)
    print("\n" + "═" * 72)
    print(f"  ✅  Pipeline complete — output saved to {out}")
    print(f"  📊  View traces → https://app.omium.ai")
    print("═" * 72 + "\n")
