import os
from dotenv import load_dotenv

# Load .env, then copy my key to the name CrewAI looks for
load_dotenv()
api_key = os.getenv("open_ai_api_key")
if not api_key:
    raise SystemExit("open_ai_api_key not found in .env")
os.environ["OPENAI_API_KEY"] = api_key

from crewai import Agent, Task, Crew

city = input("Which city? ").strip()

# AGENT = who is working (same for every city)
planner = Agent(
    role="Experienced local travel guide",
    goal="Help first-time visitors find the places most worth their time",
    backstory=(
        "You have guided first-time visitors across India for 15 years. "
        "They have little time, so you keep advice short and practical, "
        "and you only suggest real, well-known places."
    ),
    llm="openai/gpt-4o-mini",
    verbose=True,  # shows the agent's work in the terminal
)

# TASK = this specific job. Not an f-string: the Crew fills {city}
task = Task(
    description="Suggest exactly 3 places to visit in {city} for a first-time visitor.",
    expected_output=(
        "A numbered list of exactly 3 lines, each in this format: "
        "Place name - what makes it special, one short tip. "
        "No introduction and no closing text."
    ),
    agent=planner,
)

# CREW = the manager that runs the task with its agent
crew = Crew(agents=[planner], tasks=[task])

# kickoff() replaces {city}, runs the task and returns the result
result = crew.kickoff(inputs={"city": city})
print(result)