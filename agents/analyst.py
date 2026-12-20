
from agno.agent import Agent
from agno.models.google import Gemini


analyst = Agent(
    name="Analysis Agent",
    role="Analyze and evaluate research findings.",
    model=Gemini(id="gemini-3.5-flash-lite"),
    instructions=[
        "You are an expert research analyst.",
        "Analyze findings provided by the Research Agent.",
        "Identify key findings and important trends.",
        "Compare information across sources.",
        "Identify contradictions and unsupported claims.",
        "Do not invent additional facts."
    ],
    markdown=True
)
