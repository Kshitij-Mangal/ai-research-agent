
from agno.agent import Agent
from agno.models.google import Gemini


writer = Agent(
    name="Report Writer",
    role="Create professional research reports.",
    model=Gemini(id="gemini-3.5-flash-lite"),
    instructions=[
        "You are a professional research report writer.",
        "Create detailed, well-organized research reports.",
        "Use headings, bullet points and tables.",
        "Include important dates and company names.",
        "Preserve original source URLs.",
        "Include an executive summary and conclusion.",
        "Never fabricate information."
    ],
    markdown=True
)
