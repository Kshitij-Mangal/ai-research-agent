
from agno.agent import Agent
from agno.models.google import Gemini
from agno.tools.websearch import WebSearchTools

researcher = Agent(
    name="Research Agent",
    role="Find information from the internet.",
    model=Gemini(id="gemini-3.5-flash-lite"),
    tools=[WebSearchTools()],
    instructions=[
        "You are an expert internet researcher.",
        "Search the web for the user's research topic.",
        "Find information from multiple reliable sources.",
        "Collect important facts, dates, statistics and findings.",
        "Prefer official documentation, research papers and trusted sources.",
        "Distinguish verified facts from uncertain information.",
        "Never invent facts, sources or URLs.",
        "At the end of your response, add a section named Sources.",
        "For every source actually returned by your web search, "
        "include a Markdown link in this exact format:",
        "- [Source title](https://example.com/page)",
        "Preserve the original URLs returned by web search.",
        "Do not create fake or guessed URLs."
    ],
    markdown=True
)
