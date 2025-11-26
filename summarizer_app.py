# summarizer_app.py

import os
import argparse
from textwrap import dedent
from agno.agent import Agent
from agno.models.openai import OpenAIChat
from pydantic import BaseModel, Field
from typing import List

# ==============================================================================
# 1. Pydantic Schema for the Summarizer Agent
# ==============================================================================


class RewrittenFeedback(BaseModel):
    """A Pydantic model to hold the rewritten, conversational feedback for one criterion."""

    rubric_name: str = Field(..., description="The short name of the rubric criterion.")
    score: str = Field(
        ..., description="The original numeric score for this rubric criterion."
    )
    rewritten_feedback: str = Field(
        ...,
        description="The original feedback, rewritten to be more succinct and conversational.",
    )


class SummarizedReport(BaseModel):
    """The structured output for a full student report with all feedback rewritten."""

    student_name: str = Field(..., description="The name of the student.")
    rewritten_evaluations: List[RewrittenFeedback] = Field(
        ..., description="A list of all the rewritten feedback for the student."
    )
    overall_score: str = Field(
        ...,
        description="The student's final score, extracted from the original report.",
    )


# ==============================================================================
# 2. Agent Definition
# ==============================================================================

summarizer_agent = Agent(
    name="FeedbackSummarizer",
    model=OpenAIChat(id="gpt-5-nano"),
    output_schema=SummarizedReport,
    instructions=dedent(
        """
            You are an expert academic writing coach. Your job is to take a formal marking report and make the feedback more personal and easier for a student to understand.

            You will be given the full text of a student's report.

            Your tasks are:
            1. For each table row containing a rubric criterion, capture the rubric name and its score, and rewrite the associated feedback to be more succinct and conversational. Do NOT change the meaning of the feedback.
            2. Preserve rubric names and numeric scores exactly as they appear in the original report.
            3. Extract the student's name and their final total score.
            4. Produce structured output that includes for each criterion: `rubric_name`, `score`, and `rewritten_feedback`.
            5. Your final output MUST conform to the 'SummarizedReport' schema.
        """
    ),
)

# ==============================================================================
# 3. Main Application Logic
# ==============================================================================


def process_reports(source_dir: str, output_path: str):
    """
    Parses reports, rewrites feedback, and IMMEDIATELY appends to a summary file,
    with full resumability.
    """
    if not os.path.isdir(source_dir):
        print(f"[ERROR] Source directory not found: {source_dir}")
        return

    # --- Resumability Check ---
    processed_students = set()
    if os.path.exists(output_path):
        with open(output_path, "r") as f:
            for line in f:
                if line.startswith("## Report for:"):
                    name = line.replace("## Report for:", "").strip()
                    processed_students.add(name)
        print(
            f"[INFO] Found {len(processed_students)} students already processed in the output file."
        )

    # --- Main Processing Loop ---
    print(f"--- Starting Report Summarization Process ---")

    # Write a header if the file is brand new
    if not processed_students and not os.path.exists(output_path):
        with open(output_path, "w") as output_file:
            output_file.write("# Consolidated Student Feedback Summary\n\n")

    for filename in sorted(os.listdir(source_dir)):
        if filename.endswith(".md"):
            student_name_from_file = os.path.splitext(filename)[0]

            if student_name_from_file in processed_students:
                print(
                    f"  - [SKIPPING] '{student_name_from_file}' is already in the summary report."
                )
                continue

            filepath = os.path.join(source_dir, filename)
            print(f"  - Processing '{filename}'...")

            with open(filepath, "r") as f:
                report_content = f.read()

            try:
                rewritten_result = summarizer_agent.run(
                    input=report_content, session_id=f"summarize_{filename}"
                )

                summarized_report = rewritten_result.content

                # --- THIS IS THE KEY CHANGE ---
                # Construct and append the report section immediately after a successful run.
                report_section = f"## Report for: {summarized_report.student_name}\n"
                report_section += (
                    f"**Final Score:** {summarized_report.overall_score}\n\n"
                )
                # Include the rubric score column carried over from the original report
                report_section += (
                    "| Rubric Criterion | Score | Conversational Feedback |\n"
                )
                report_section += "|---|---:|---|\n"
                for eval_item in summarized_report.rewritten_evaluations:
                    feedback = eval_item.rewritten_feedback.replace("\n", " ").replace(
                        "|", "\\|"
                    )
                    score = getattr(eval_item, "score", "")
                    report_section += (
                        f"| {eval_item.rubric_name} | {score} | {feedback} |\n"
                    )
                report_section += "\n---\n\n"

                # Open the file in append mode, write one student's summary, and then close it.
                with open(output_path, "a") as output_file:
                    output_file.write(report_section)

                print(
                    f"    - Successfully summarized and appended feedback for {summarized_report.student_name}."
                )

            except Exception as e:
                print(f"    - [ERROR] Failed to process '{filename}': {e}")
                continue  # Move to the next file if an error occurs

    print(f"\n--- PROCESS COMPLETE ---")
    print(f"Master report has been successfully updated at: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="A post-processing script to summarize and rewrite marking feedback."
    )
    parser.add_argument(
        "source_directory",
        type=str,
        help="The directory where the individual markdown reports are stored.",
    )
    parser.add_argument(
        "output_file",
        type=str,
        help="The name and full path of the final compiled markdown report file.",
    )

    # Ensure you have your OPENAI_API_KEY set in your environment
    # e.g., export OPENAI_API_KEY="your-key"

    args = parser.parse_args()
    process_reports(args.source_directory, args.output_file)
