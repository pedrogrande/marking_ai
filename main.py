# main.py
import argparse
from database import setup_assignment_from_directory
from workflows import run_marking_job
from agents import (
    marking_agent,
    moderator_agent,
    reporting_agent,
    get_model,
)  # Import the get_model function

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Automated Marking Application")
    parser.add_argument(
        "assignment_name", type=str, help="The name of the assignment to mark."
    )
    parser.add_argument("course_name", type=str, help="The name of the course.")
    parser.add_argument(
        "context_dir",
        type=str,
        help="Directory containing assignment brief and rubric.csv.",
    )
    parser.add_argument(
        "submissions_dir",
        type=str,
        help="Directory containing student PDF submissions.",
    )
    parser.add_argument(
        "--strictness",
        type=str,
        choices=["undergrad", "postgrad"],
        default="undergrad",
        help="Set the marking strictness.",
    )
    parser.add_argument(
        "--test", action="store_true", help="Run in test mode on only 3 submissions."
    )
    parser.add_argument(
        "--model_provider",
        type=str,
        choices=["gemini", "openai"],
        default="gemini",
        help="Specify the model provider (gemini or openai).",
    )

    args = parser.parse_args()

    # --- THE FIX IS HERE: Set the model for each agent based on the user's choice ---
    selected_model = get_model(args.model_provider)
    marking_agent.model = selected_model
    moderator_agent.model = selected_model
    reporting_agent.model = selected_model

    # First, ensure you have set the correct API key in your environment
    # For Gemini: export GOOGLE_API_KEY="your-key"
    # For OpenAI: export OPENAI_API_KEY="your-key"

    assignment_id = setup_assignment_from_directory(
        args.assignment_name,
        args.course_name,
        args.context_dir,
        args.submissions_dir,
        args.strictness,
    )

    run_marking_job(assignment_id, test_run=args.test)
