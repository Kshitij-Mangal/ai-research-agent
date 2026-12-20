
import re
from urllib.parse import urlparse

from sqlalchemy import select

from app.database import SessionLocal
from app.models import ResearchJob, Report, Source


# ==========================================
# 1. CREATE RESEARCH JOB
# ==========================================

def create_research(topic: str):

    with SessionLocal() as db:

        research = ResearchJob(
            topic=topic,
            status="pending"
        )

        db.add(research)
        db.commit()
        db.refresh(research)

        return research.id


# ==========================================
# 2. SAVE FINAL REPORT
# ==========================================

def save_report(research_id, content: str):

    with SessionLocal() as db:

        research = db.get(ResearchJob, research_id)

        if research is None:
            raise ValueError("Research job not found")

        report = Report(
            research_id=research_id,
            content=content,
            format="markdown"
        )

        db.add(report)

        research.status = "completed"

        db.commit()
        db.refresh(report)

        return report.id


# ==========================================
# 3. EXTRACT SOURCE URLS
# ==========================================

def extract_sources(content: str):

    sources = []
    seen_urls = set()

    # Extract Markdown links: [Title](URL)
    markdown_links = re.findall(
        r"\[([^\]]+)\]\((https?://[^)\s]+)\)",
        content
    )

    for title, url in markdown_links:

        url = url.rstrip(".,;:!?")

        if url not in seen_urls:

            seen_urls.add(url)

            sources.append({
                "title": title.strip(),
                "url": url
            })

    # Extract plain URLs not already captured
    plain_urls = re.findall(
        r"https?://[^\s<>\])]+",
        content
    )

    for url in plain_urls:

        url = url.rstrip(".,;:!?")

        if url not in seen_urls:

            seen_urls.add(url)

            domain = urlparse(url).netloc

            sources.append({
                "title": domain or url,
                "url": url
            })

    return sources


# ==========================================
# 4. SAVE SOURCES IN POSTGRESQL
# ==========================================

def save_sources(research_id, sources):

    saved_count = 0

    with SessionLocal() as db:

        research = db.get(ResearchJob, research_id)

        if research is None:
            raise ValueError("Research job not found")

        for source_data in sources:

            url = source_data["url"]

            # Avoid duplicate URLs for this research job
            existing = db.scalar(
                select(Source).where(
                    Source.research_id == research_id,
                    Source.url == url
                )
            )

            if existing:
                continue

            source = Source(
                research_id=research_id,
                title=source_data["title"],
                url=url
            )

            db.add(source)
            saved_count += 1

        db.commit()

    return saved_count


# ==========================================
# 5. GET SAVED REPORTS
# ==========================================

def get_report(research_id):

    with SessionLocal() as db:

        research = db.get(ResearchJob, research_id)

        if research is None:
            return None

        return [
            {
                "id": str(report.id),
                "content": report.content,
                "format": report.format
            }
            for report in research.reports
        ]
