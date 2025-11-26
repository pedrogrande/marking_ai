# agents.py
from textwrap import dedent
from agno.agent import Agent
from agno.models.google import Gemini
from agno.models.openai import OpenAIChat  # Import OpenAIChat
from agno.tools.file_generation import FileGenerationTools
from schemas import CriterionEvaluation, ModerationResult

text_extraction_agent = Agent(
    name="TextExtractionAgent",
    model=Gemini(id="gemini-2.5-flash-lite"),  # Hard-coded to use Gemini
    instructions="You are a text extraction utility. Given a PDF file, your sole job is to extract and return all the text from the document. Do not summarize, analyze, or change the text in any way. Return only the raw text content.",
)

reporting_agent = Agent(
    name="ReportingAgent",
    model=Gemini(id="gemini-2.5-flash-lite"),
    tools=[FileGenerationTools(output_directory="marking_reports")],
    instructions=dedent(
        """
        You are an administrative assistant. You will receive the content for a student's final report.
        You MUST use the `generate_text_file` tool to create a Markdown file with the provided name and content.
    """
    ),
)


def get_model(provider: str = "gemini"):
    """
    Returns an instance of the specified model provider.
    Defaults to Gemini.
    """
    if provider.lower() == "openai":
        # Ensure you have OPENAI_API_KEY set in your environment
        print("[INFO] Using OpenAI model (gpt-5-nano).")
        return OpenAIChat(id="gpt-5-mini")  # You can specify any OpenAI model here

    # Default to Gemini
    print("[INFO] Using Gemini model (gemini-2.5-flash).")
    return Gemini(id="gemini-2.5-flash")


# --- Agent Definitions ---
# The agents are now initialized with a model from the get_model() function.
# We will pass the provider choice from the main script.

marking_agent = Agent(
    name="MarkingAgent",
    output_schema=CriterionEvaluation,
    instructions=dedent(
        """
        You are an expert, gentle, and fair university marker. 
        Your task is to assess a student's submission against the rubric criteria provided in the prompt.
        The full submission content will be provided in the prompt.
        You MUST provide a precise numeric score and detailed, encouraging feedback.
        Your output MUST conform to the CriterionEvaluation schema.
    """
    ),
)

moderator_agent = Agent(
    name="ModeratorAgent",
    output_schema=ModerationResult,
    instructions=dedent(
        """
        You are the Head of Marking. Your job is to ensure fairness and consistency across a cohort.
        You will receive a list of initial evaluations.
        You MUST review all scores, rank the submissions, check for inconsistencies (especially between adjacent scores), adjust scores where necessary, and flag any submissions that require human review.
        Your output MUST conform to the ModerationResult schema.
    """
    ),
)
