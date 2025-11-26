# database.py
import os
import csv
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    Boolean,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import declarative_base, sessionmaker, relationship

DATABASE_FILE = "tmp/marking_database.db"
engine = create_engine(f"sqlite:///{DATABASE_FILE}")
Base = declarative_base()
Session = sessionmaker(bind=engine)

# --- Database Models ---


class Assignment(Base):
    __tablename__ = "assignments"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    course = Column(String)
    strictness = Column(String)
    rubrics = relationship("Rubric", back_populates="assignment")
    submissions = relationship("StudentSubmission", back_populates="assignment")


class Rubric(Base):
    __tablename__ = "rubrics"
    id = Column(Integer, primary_key=True)
    assignment_id = Column(Integer, ForeignKey("assignments.id"))
    short_name = Column(String)
    max_score = Column(Float)
    explanation = Column(Text)
    hd_req = Column(Text)
    di_req = Column(Text)
    cr_req = Column(Text)
    pa_req = Column(Text)
    assignment = relationship("Assignment", back_populates="rubrics")


class StudentSubmission(Base):
    __tablename__ = "student_submissions"
    id = Column(Integer, primary_key=True)
    assignment_id = Column(Integer, ForeignKey("assignments.id"))
    student_name = Column(String)
    file_path = Column(String)
    marking_status = Column(String, default="pending")
    total_score = Column(Float, default=0.0)
    final_rank = Column(Integer, default=0)
    assignment = relationship("Assignment", back_populates="submissions")
    extracted_text = Column(Text, nullable=True)


class SubmissionRubric(Base):
    __tablename__ = "submission_rubrics"
    id = Column(Integer, primary_key=True)
    rubric_id = Column(Integer, ForeignKey("rubrics.id"))
    student_submission_id = Column(Integer, ForeignKey("student_submissions.id"))
    score = Column(Float)
    feedback = Column(Text)
    moderator_flag = Column(Boolean, default=False)
    moderator_notes = Column(Text, nullable=True)


# --- Database Utility Function ---


def setup_assignment_from_directory(
    assignment_name: str,
    course_name: str,
    context_dir: str,
    submissions_dir: str,
    strictness: str,
) -> int:
    """Reads context files and populates the database for a new assignment run."""
    Base.metadata.create_all(engine)
    db_session = Session()

    assignment = db_session.query(Assignment).filter_by(name=assignment_name).first()
    if not assignment:
        assignment = Assignment(
            name=assignment_name, course=course_name, strictness=strictness
        )
        db_session.add(assignment)
        db_session.commit()

    assignment_id = assignment.id

    rubric_file = os.path.join(context_dir, "rubric.csv")
    with open(rubric_file, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            existing_rubric = (
                db_session.query(Rubric)
                .filter_by(assignment_id=assignment.id, short_name=row["short_name"])
                .first()
            )
            if not existing_rubric:
                db_session.add(
                    Rubric(
                        assignment_id=assignment.id,
                        short_name=row["short_name"],
                        max_score=float(row["max_score"]),
                        explanation=row["explanation"],
                        hd_req=row["hd_requirements"],
                        di_req=row["di_requirements"],
                        cr_req=row["cr_requirements"],
                        pa_req=row["pa_requirements"],
                    )
                )

    for pdf_file in os.listdir(submissions_dir):
        if pdf_file.endswith(".pdf"):
            student_name = os.path.splitext(pdf_file)[0]
            existing_submission = (
                db_session.query(StudentSubmission)
                .filter_by(assignment_id=assignment.id, student_name=student_name)
                .first()
            )
            if not existing_submission:
                db_session.add(
                    StudentSubmission(
                        assignment_id=assignment.id,
                        student_name=student_name,
                        file_path=os.path.join(submissions_dir, pdf_file),
                    )
                )

    db_session.commit()
    db_session.close()
    print(f"Successfully set up assignment '{assignment_name}' in the database.")
    return assignment_id
