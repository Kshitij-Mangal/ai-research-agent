
import os
import time
from pathlib import Path

from dotenv import load_dotenv

# Load environment variables before importing agents or other API-dependent modules.
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

if not os.getenv("GOOGLE_API_KEY"):
    raise RuntimeError("GOOGLE_API_KEY missing. Check your .env file.")

from agents.researcher import researcher
from agents.analyst import analyst
from agents.writer import writer

from app.database import SessionLocal
from app.models import ResearchJob, AgentRun

from repositories.research_repository import (
    create_research,
    save_report,
    extract_sources,
    save_sources,
)

from rag.retrieval import retrieve_context
from rag.ingestion import ingest_report


# ==========================================
# 1. SAVE AGENT EXECUTION
# ==========================================

def save_agent_execution(
    research_id,
    agent_name,
    status,
    execution_time,
):
    with SessionLocal() as db:
        run = AgentRun(
            research_id=research_id,
            agent_name=agent_name,
            status=status,
            execution_time=round(execution_time, 3),
            metadata_={},
        )

        db.add(run)
        db.commit()


# ==========================================
# 2. UPDATE RESEARCH STATUS
# ==========================================

def update_research_status(research_id, status):
    with SessionLocal() as db:
        research = db.get(ResearchJob, research_id)

        if research:
            research.status = status
            db.commit()


# ==========================================
# 3. RUN AGENT AND TRACK EXECUTION
# ==========================================

def run_and_track(agent, agent_name, research_id, task):
    start_time = time.perf_counter()

    try:
        print(f"\nRunning {agent_name}...")

        response = agent.run(task)

        content = str(response.content or "")

        error_markers = [
            "No API key was provided",
            "GOOGLE_API_KEY not set",
            "API key not valid",
            "Error code: 429",
            "RESOURCE_EXHAUSTED",
        ]

        if not content.strip():
            raise RuntimeError(
                f"{agent_name} returned empty output."
            )

        if any(
            marker.lower() in content.lower()
            for marker in error_markers
        ):
            raise RuntimeError(
                f"{agent_name} returned an API error: {content}"
            )

        execution_time = time.perf_counter() - start_time

        save_agent_execution(
            research_id,
            agent_name,
            "completed",
            execution_time,
        )

        print(
            f"{agent_name} completed in "
            f"{execution_time:.2f} seconds."
        )

        return content

    except Exception:
        execution_time = time.perf_counter() - start_time

        save_agent_execution(
            research_id,
            agent_name,
            "failed",
            execution_time,
        )

        print(f"{agent_name} failed.")

        raise


# ==========================================
# 4. MAIN RESEARCH PIPELINE
# ==========================================

def execute_research(query, research_id=None):

    if research_id is None:
        research_id = create_research(query)

    print("\nResearch ID:", research_id)

    try:
        update_research_status(research_id, "processing")

        # ----------------------------------
        # STAGE 1: RESEARCH AGENT + RAG
        # ----------------------------------

        print("\nRetrieving previous research...")

        try:
            previous_research = retrieve_context(query)

        except Exception as error:
            print(f"RAG retrieval unavailable: {error}")
            previous_research = (
                "No previous research context available."
            )

        research_task = f"""
        Research the following topic:

        {query}

        Previous research context retrieved from our database:

        {previous_research}

        Use previous research only when relevant.
        Treat it as background information, not verified facts.
        Verify important claims using current web sources.
        Do not copy unsupported claims from previous research.
        """

        research_output = run_and_track(
            researcher,
            "Research Agent",
            research_id,
            research_task,
        )

        # ----------------------------------
        # STAGE 2: EXTRACT AND SAVE SOURCES
        # ----------------------------------

        sources = extract_sources(research_output)

        saved_count = save_sources(
            research_id,
            sources,
        )

        print("\nSources found:", len(sources))
        print("New sources saved:", saved_count)

        if sources:
            for source in sources:
                print(
                    f"- {source['title']}: {source['url']}"
                )

            sources_text = "\n".join(
                f"- {source['title']}: {source['url']}"
                for source in sources
            )

        else:
            sources_text = "No source URLs were extracted."

            print(
                "Warning: No source URLs found in research output."
            )

        # ----------------------------------
        # STAGE 3: ANALYSIS AGENT
        # ----------------------------------

        analysis_task = f"""
        Analyze the following research findings.

        Identify:
        1. Important findings
        2. Key trends
        3. Technical comparisons
        4. Contradictions
        5. Missing information
        6. Reliability of the findings

        Research findings:

        {research_output}

        Collected sources:

        {sources_text}
        """

        analysis_output = run_and_track(
            analyst,
            "Analysis Agent",
            research_id,
            analysis_task,
        )

        # ----------------------------------
        # STAGE 4: REPORT WRITER
        # ----------------------------------

        writer_task = f"""
        Create a professional research report.

        Include:
        1. Executive Summary
        2. Introduction
        3. Detailed Findings
        4. Technical Analysis
        5. Comparison Tables where useful
        6. Conclusion
        7. References

        Research findings:

        {research_output}

        Analysis:

        {analysis_output}

        Verified source URLs collected from research:

        {sources_text}

        Preserve these URLs in the final report.
        Do not invent any references.
        """

        report_output = run_and_track(
            writer,
            "Report Writer",
            research_id,
            writer_task,
        )

        # ----------------------------------
        # STAGE 5: SAVE FINAL REPORT
        # ----------------------------------

        report_id = save_report(
            research_id,
            report_output,
        )

        print("\nReport saved successfully:", report_id)

        # ----------------------------------
        # STAGE 6: INGEST REPORT INTO RAG
        # ----------------------------------

        try:
            print("\nIngesting report into RAG...")

            chunk_count = ingest_report(report_id)

            print(
                f"RAG ingestion completed. "
                f"{chunk_count} chunks stored."
            )

        except Exception as error:
            # Report is already safely saved.
            # RAG failure must not fail the research job.
            print(
                f"WARNING: RAG ingestion failed for "
                f"report {report_id}: {error}"
            )

        # ----------------------------------
        # STAGE 7: DISPLAY FINAL REPORT
        # ----------------------------------

        print("\n====================================")
        print("   RESEARCH COMPLETED SUCCESSFULLY")
        print("====================================")

        print("\nResearch ID:", research_id)
        print("Report ID:", report_id)
        print("Sources saved:", saved_count)

        print("\n========== FINAL RESEARCH REPORT ==========\n")

        print(report_output)

    except Exception as error:

        update_research_status(
            research_id,
            "failed",
        )

        print("\n====================================")
        print("          RESEARCH FAILED")
        print("====================================")

        print("Error:", error)

        raise


# ==========================================
# 5. USER INPUT
# ==========================================

def get_research_query():

    print("\nEnter your research topic.")
    print("Press ENTER on an empty line to start.")
    print("Type 'exit' to quit.\n")

    lines = []

    while True:

        line = input()

        if not line.strip():
            break

        lines.append(line)

    return "\n".join(lines).strip()


# ==========================================
# 6. APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    print("\n====================================")
    print("          AI RESEARCH SYSTEM")
    print("====================================")

    while True:

        query = get_research_query()

        if query.lower() == "exit":

            print("\nResearch system stopped.")
            break

        if not query:

            print("\nPlease enter a research topic.")
            continue

        execute_research(query)

        print("\n" + "=" * 60)
