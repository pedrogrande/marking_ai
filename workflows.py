# workflows.py
import os
from agno.media import File
from database import Session, Assignment, StudentSubmission, SubmissionRubric, Rubric
from agents import (
    marking_agent,
    moderator_agent,
    reporting_agent,
    text_extraction_agent,
)


def run_marking_job(assignment_id: int, test_run: bool = False):
    """Main function to execute the marking job."""
    db_session = Session()
    assignment = db_session.get(Assignment, assignment_id)
    all_submissions = (
        db_session.query(StudentSubmission).filter_by(assignment_id=assignment_id).all()
    )

    submissions_to_process = all_submissions[:3] if test_run else all_submissions
    run_type = "TEST RUN" if test_run else "FULL RUN"
    print(f"--- Starting {run_type} for {len(submissions_to_process)} submissions ---")

    if not submissions_to_process:
        print("No submissions to process. Exiting.")
        return

    print("\n[PROGRESS] Starting Text Extraction...")
    for submission in submissions_to_process:
        if submission.extracted_text:
            print(
                f"  - [SKIPPING] Text for '{submission.student_name}' already exists."
            )
            continue

        print(f"  - Extracting text from '{submission.student_name}'...")
        extraction_result = text_extraction_agent.run(
            input="Extract the text from the attached PDF.",
            files=[File(filepath=submission.file_path)],
        )
        submission.extracted_text = extraction_result.content
        db_session.commit()
    print("[PROGRESS] Text Extraction complete.")

    assignment_brief_path = os.path.join(
        os.path.dirname(submissions_to_process[0].file_path),
        "../context/assignment_brief.md",
    )
    with open(assignment_brief_path, "r") as f:
        assignment_brief = f.read()

    # In workflows.py, after the "STEP 1: TEXT EXTRACTION" block,
    # replace the entire marking and moderation loop with this:

    # --- STEP 2: MARKING AND MODERATION ---
    for rubric in assignment.rubrics:
        print(f"\n[PROGRESS] Starting marking for criterion: '{rubric.short_name}'")

        # Check which submissions are already marked for this rubric to allow resuming
        already_marked_ids = {
            mark.student_submission_id
            for mark in db_session.query(SubmissionRubric).filter_by(
                rubric_id=rubric.id
            )
        }

        submissions_to_mark = [
            sub for sub in submissions_to_process if sub.id not in already_marked_ids
        ]

        if not submissions_to_mark:
            print(
                f"  - All submissions already marked for '{rubric.short_name}'. Skipping."
            )
            continue

        # Build the detailed context string for the rubric
        detailed_rubric_context = f"""
        - Criterion Name: {rubric.short_name}
        - Maximum Score: {rubric.max_score}
        - Explanation: {rubric.explanation}
        - Grade Descriptors:
        - High Distinction (HD, 80-100%): {rubric.hd_req}
        - Distinction (DI, 70-79%): {rubric.di_req}
        - Credit (CR, 60-69%): {rubric.cr_req}
        - Pass (PA, 50-59%): {rubric.pa_req}
        """

        initial_evaluations = []
        for submission in submissions_to_mark:
            # Skip if text extraction failed in the previous step
            if not submission.extracted_text:
                print(
                    f"  - [SKIPPING] No extracted text for '{submission.student_name}'."
                )
                continue

            print(
                f"  - Marking '{submission.student_name}' for '{rubric.short_name}'..."
            )

            # --- THIS IS THE KEY CHANGE ---
            # The prompt now includes the full context and the extracted text.
            # The agent no longer receives a 'File' object.

            final_prompt = f"""
            **Assignment Brief:**
            {assignment_brief}
            **Rubric Details:**
            {detailed_rubric_context}
            **Strictness Level:** {assignment.strictness}
            **Submission Text:**
            {submission.extracted_text}
            Please evaluate the submission based on all the context provided.
            """

            evaluation_result = marking_agent.run(
                input=final_prompt,
                session_id=f"mark_{submission.id}_{rubric.id}",
                # No 'files' or 'instructions_kwargs' needed here anymore!
            )

            structured_content = evaluation_result.content
            initial_evaluations.append(structured_content)

            db_session.add(
                SubmissionRubric(
                    rubric_id=rubric.id,
                    student_submission_id=submission.id,
                    score=structured_content.score,
                    feedback=structured_content.feedback,
                )
            )
            db_session.commit()

            all_evals_for_rubric = (
                db_session.query(SubmissionRubric).filter_by(rubric_id=rubric.id).all()
            )
            moderation_input = [
                {
                    "student_name": db_session.get(
                        StudentSubmission, eval.student_submission_id
                    ).student_name,
                    "score": eval.score,
                    "feedback": eval.feedback,
                }
                for eval in all_evals_for_rubric
            ]

        moderation_result = moderator_agent.run(
            input="Please moderate these initial evaluations for consistency.",
            session_id=f"moderate_{assignment.id}_{rubric.id}",
            additional_data={"initial_evaluations": moderation_input},
        )

        # Update the database with moderated scores and flags
        moderated_content = moderation_result.content
        for moderated_eval in moderated_content.moderated_evaluations:
            submission_rubric_to_update = (
                db_session.query(SubmissionRubric)
                .join(StudentSubmission)
                .filter(
                    StudentSubmission.student_name == moderated_eval.student_name,
                    SubmissionRubric.rubric_id == rubric.id,
                )
                .first()
            )

            if submission_rubric_to_update:
                submission_rubric_to_update.score = moderated_eval.score
                if moderated_eval.student_name in moderated_content.flagged_students:
                    submission_rubric_to_update.moderator_flag = True
                    submission_rubric_to_update.moderator_notes = (
                        "Flagged for inconsistency."
                    )
        db_session.commit()

        print(f"[CO-PILOT] Moderation complete for '{rubric.short_name}'.")

    print("\n[PROGRESS] Marking and moderation complete.")
    print("\n[PROGRESS] Generating final reports...")
    for submission in submissions_to_process:
        report_filename = f"{submission.student_name}.md"
        # Sanitize student filenames to avoid problematic characters and spaces
        safe_filename = "".join(
            c if c.isalnum() or c in " .-_()" else "_" for c in report_filename
        )
        report_path = os.path.join("marking_reports", safe_filename)

        if os.path.exists(report_path):
            print(
                f"  - [SKIPPING] Report for '{submission.student_name}' already exists."
            )
            continue

        print(f"  - Generating report for {submission.student_name}...")

        all_marks = (
            db_session.query(SubmissionRubric)
            .filter_by(student_submission_id=submission.id)
            .all()
        )
        total_score = sum(mark.score for mark in all_marks)

        # --- THE FIX IS HERE: Construct the full report content first ---
        report_content = f"## Final Report for {submission.student_name}\n\n"
        report_content += "| Rubric Criterion | Score | Feedback |\n"
        report_content += "|---|---|---|\n"
        for mark in all_marks:
            rubric_obj = db_session.get(Rubric, mark.rubric_id)
            rubric_name = (
                rubric_obj.short_name if rubric_obj is not None else "(unknown)"
            )
            # Basic formatting to ensure feedback doesn't break the markdown table
            # Escape pipe characters with a backslash for markdown table safety
            feedback = mark.feedback.replace("\n", " ").replace("|", "\\|")
            report_content += f"| {rubric_name} | {mark.score} | {feedback} |\n"

        overall_feedback = "Overall, a solid effort. Keep focusing on developing your critical analysis."
        report_content += f"\n**Total Score:** {total_score}\n"
        report_content += f"**Overall Feedback:** {overall_feedback}\n"

        # Instead of calling the remote reporting agent/tool (which can cause
        # the model provider to attempt fetching or returning file:// URLs and
        # fail), write the report directly to disk.
        os.makedirs("marking_reports", exist_ok=True)
        report_file_path = report_path
        with open(report_file_path, "w", encoding="utf-8") as rf:
            rf.write(report_content)
        print(f"  - [WRITTEN] Report saved to {report_file_path}")

    print("\n--- MARKING JOB COMPLETE ---")
    db_session.close()
