# Personal chef agent — the version LangGraph Studio loads (see langgraph.json -> "agent").
# Key concepts:
#   Agent         = LLM that loops, calling tools until it can answer
#   @tool         = Python function the LLM can call (docstring = when to use it)
#   system_prompt = the agent's role and rules
#   No checkpointer here: Studio / LangGraph server handles memory itself

from dotenv import load_dotenv

load_dotenv()  # load API keys (OpenAI, Tavily) from .env

from langchain.tools import tool
from typing import Dict, Any
from tavily import TavilyClient

tavily_client = TavilyClient()  # web search API

# @tool turns a function into a tool; the docstring tells the LLM when to use it
@tool
def web_search(query: str) -> Dict[str, Any]:

    """Search the web for information"""

    return tavily_client.search(query)

# System prompt = the agent's role and rules
system_prompt = """

You are a personal chef. The user will give you a list of ingredients they have left over in their house.

Using the web search tool, search the web for recipes that can be made with the ingredients they have.

Return recipe suggestions and eventually the recipe instructions to the user, if requested.

"""

from langchain.agents import create_agent

# Agent = LLM + tools + prompt; Studio finds it by this variable name
agent = create_agent(
    model="gpt-5-nano",
    tools=[web_search],
    system_prompt=system_prompt
)