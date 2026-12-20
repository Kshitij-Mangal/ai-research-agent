
from uuid import UUID
from agent import execute_research

from fastapi import FastAPI, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field

from sqlalchemy import select, text

from app.database import SessionLocal, engine
from app.models import ResearchJob, Report, Source, AgentRun



# ==========================================
# 1. INITIALIZE FASTAPI
# ==========================================

app = FastAPI(
    title="AI Research Agent API",
    description="Multi-agent AI research system using Agno and PostgreSQL",
    version="1.0.0"
)


# ==========================================
# 2. REQUEST SCHEMA
# ==========================================

class ResearchRequest(BaseModel):

    topic: str = Field(
        min_length=5,
        max_length=1000,
        description="Research topic"
    )


# ==========================================
# 3. HEALTH CHECK
# ==========================================

@app.get("/health")
def health_check():

    try:

        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except Exception as error:

        raise HTTPException(
            status_code=503,
            detail=f"Database unavailable: {str(error)}"
        )


# ==========================================
# 4. SUBMIT RESEARCH JOB
# ==========================================

@app.post("/research", status_code=202)
def submit_research(
    request: ResearchRequest,
    background_tasks: BackgroundTasks
):

    with SessionLocal() as db:

        research = ResearchJob(
            topic=request.topic,
            status="pending"
        )

        db.add(research)
        db.commit()
        db.refresh(research)

        research_id = research.id

    # Execute research in the background
    background_tasks.add_task(
        execute_research,
        request.topic,
        research_id
    )

    return {
        "message": "Research job submitted successfully",
        "research_id": str(research_id),
        "status": "pending"
    }


# ==========================================
# 5. GET RESEARCH JOB STATUS
# ==========================================

@app.get("/research/{research_id}")
def get_research_status(research_id: UUID):

    with SessionLocal() as db:

        research = db.get(ResearchJob, research_id)

        if research is None:

            raise HTTPException(
                status_code=404,
                detail="Research job not found"
            )

        return {
            "research_id": str(research.id),
            "topic": research.topic,
            "status": research.status,
            "created_at": research.created_at
        }


# ==========================================
# 6. GET FINAL RESEARCH REPORT
# ==========================================

@app.get("/research/{research_id}/report")
def get_research_report(research_id: UUID):

    with SessionLocal() as db:

        research = db.get(ResearchJob, research_id)

        if research is None:

            raise HTTPException(
                status_code=404,
                detail="Research job not found"
            )

        reports = db.scalars(
            select(Report)
            .where(Report.research_id == research_id)
            .order_by(Report.created_at.desc())
        ).all()

        if not reports:

            raise HTTPException(
                status_code=404,
                detail="Report not generated yet"
            )

        return {
            "research_id": str(research_id),
            "reports": [
                {
                    "report_id": str(report.id),
                    "content": report.content,
                    "format": report.format,
                    "created_at": report.created_at
                }
                for report in reports
            ]
        }


# ==========================================
# 7. GET RESEARCH SOURCES
# ==========================================

@app.get("/research/{research_id}/sources")
def get_research_sources(research_id: UUID):

    with SessionLocal() as db:

        research = db.get(ResearchJob, research_id)

        if research is None:

            raise HTTPException(
                status_code=404,
                detail="Research job not found"
            )

        sources = db.scalars(
            select(Source)
            .where(Source.research_id == research_id)
            .order_by(Source.created_at.desc())
        ).all()

        return {
            "research_id": str(research_id),
            "total_sources": len(sources),
            "sources": [
                {
                    "source_id": str(source.id),
                    "title": source.title,
                    "url": source.url,
                    "created_at": source.created_at
                }
                for source in sources
            ]
        }



# ==========================================
# 8. GET AGENT EXECUTION HISTORY
# ==========================================

@app.get("/research/{research_id}/agent-runs")
def get_agent_runs(research_id: UUID):

    with SessionLocal() as db:

        research = db.get(ResearchJob, research_id)

        if research is None:
            raise HTTPException(
                status_code=404,
                detail="Research job not found"
            )

        agent_runs = db.scalars(
            select(AgentRun)
            .where(AgentRun.research_id == research_id)
            .order_by(AgentRun.created_at.asc())
        ).all()

        return {
            "research_id": str(research_id),
            "total": len(agent_runs),
            "agent_runs": [
                {
                    "agent_name": run.agent_name,
                    "status": run.status,
                    "execution_time": (
                        float(run.execution_time)
                        if run.execution_time is not None
                        else None
                    ),
                    "created_at": run.created_at
                }
                for run in agent_runs
            ]
        }







