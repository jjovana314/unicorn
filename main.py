from contextlib import asynccontextmanager
import io
import os
import re
from uuid import uuid4

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from pypdf import PdfReader
from sqlalchemy import JSON, Float, ForeignKey, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from dotenv import load_dotenv

load_dotenv()

from evaluator import CvEvaluator
from schemas import (
    CriteriaCreateRequest,
    CriteriaResponse,
    CvEvaluationResponse,
)

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL environment variable is not set.")

engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


class CriteriaRow(Base):
    __tablename__ = "criteria_sets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    role_title: Mapped[str] = mapped_column(String(200), nullable=False)
    seniority_level: Mapped[str | None] = mapped_column(String(50), nullable=True)
    required_skills: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    nice_to_have: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    min_years_experience: Mapped[float | None] = mapped_column(Float, nullable=True)
    education: Mapped[str | None] = mapped_column(String(200), nullable=True)
    languages: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    work_mode: Mapped[str | None] = mapped_column(String(50), nullable=True)
    location: Mapped[str | None] = mapped_column(String(120), nullable=True)
    domain: Mapped[str | None] = mapped_column(String(120), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class ApplicationRow(Base):
    __tablename__ = "applications"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    criteria_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("criteria_sets.id"), nullable=False
    )
    candidate_name: Mapped[str] = mapped_column(String(200), nullable=False)
    candidate_email: Mapped[str] = mapped_column(String(200), nullable=False)
    candidate_phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    candidate_location: Mapped[str | None] = mapped_column(String(120), nullable=True)
    cv_text: Mapped[str] = mapped_column(Text, nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    weak_points: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    matches: Mapped[list[dict]] = mapped_column(JSON, nullable=False)


def extract_cv_text(file: UploadFile, raw_bytes: bytes) -> str:
    filename = (file.filename or "").lower()
    if filename.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(raw_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()
    if filename.endswith((".txt", ".md")):
        return raw_bytes.decode("utf-8", errors="replace").strip()
    raise HTTPException(
        status_code=400,
        detail="Unsupported file format. Upload a .pdf, .txt, or .md file.",
    )


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    app.state.evaluator = CvEvaluator()
    yield


app = FastAPI(title="CV Screening API", lifespan=lifespan)


@app.post("/api/v1/criteria", response_model=CriteriaResponse, status_code=201)
def create_criteria(
    payload: CriteriaCreateRequest,
    db: Session = Depends(get_db),
) -> CriteriaResponse:
    row = CriteriaRow(
        id=str(uuid4()),
        company_name=payload.company_name,
        role_title=payload.role_title,
        seniority_level=payload.seniority_level,
        required_skills=payload.required_skills,
        nice_to_have=payload.nice_to_have,
        min_years_experience=payload.min_years_experience,
        education=payload.education,
        languages=payload.languages,
        work_mode=payload.work_mode,
        location=payload.location,
        domain=payload.domain,
        notes=payload.notes,
    )
    db.add(row)
    db.commit()
    db.refresh(row)

    return CriteriaResponse(
        id=row.id,
        company_name=row.company_name,
        role_title=row.role_title,
        seniority_level=row.seniority_level,
        required_skills=row.required_skills,
        nice_to_have=row.nice_to_have,
        min_years_experience=row.min_years_experience,
        education=row.education,
        languages=row.languages,
        work_mode=row.work_mode,
        location=row.location,
        domain=row.domain,
        notes=row.notes,
    )


def parse_candidate_info(cv_text: str) -> tuple[str, str, str | None, str | None]:
    lines = [line.strip() for line in cv_text.splitlines() if line.strip()]

    # 1. Ime — obično prvi red u CV-ju
    full_name = lines[0][:200] if lines else "Unknown Candidate"

    # 2. Email
    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", cv_text)
    email = email_match.group(0) if email_match else "unknown@example.com"

    # 3. Telefon (npr. (+381) 60 141 9979 ili +381 60 ...)
    phone_match = re.search(
        r"(\+?\d{1,3}[\s.-]?)?\(?\d{2,4}\)?[\s.-]?\d{2,4}[\s.-]?\d{3,4}",
        cv_text,
    )
    phone = phone_match.group(0).strip() if phone_match else None

    # 4. Lokacija — npr. "City, Country" ili poznati gradovi iz zaglavlja
    location: str | None = None
    header_text = " | ".join(lines[:4])
    loc_match = re.search(
        r"\b([A-Z][a-zA-ZšđčćžŠĐČĆŽ]+,\s*[A-Z][a-zA-ZšđčćžŠĐČĆŽ]+)\b",
        header_text,
    )
    if loc_match:
        location = loc_match.group(1)[:120]

    return full_name, email, phone, location


@app.put("/api/v1/applications/{criteria_id}", response_model=CvEvaluationResponse, status_code=201)
async def submit_application(
    criteria_id: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> CvEvaluationResponse:
    criteria = db.execute(
        select(CriteriaRow).where(CriteriaRow.id == criteria_id)
    ).scalar_one_or_none()

    if criteria is None:
        raise HTTPException(status_code=404, detail="Criteria set not found.")

    raw_bytes = await file.read()
    cv_text = extract_cv_text(file=file, raw_bytes=raw_bytes)
    if len(cv_text) < 20:
        raise HTTPException(
            status_code=400,
            detail="Could not extract enough text from the uploaded CV file.",
        )

    full_name, email, phone, location = parse_candidate_info(cv_text)

    evaluator: CvEvaluator = app.state.evaluator
    score, weak_points, matches = evaluator.evaluate(criteria=criteria, cv_text=cv_text)

    app_row = ApplicationRow(
        id=str(uuid4()),
        criteria_id=criteria.id,
        candidate_name=full_name,
        candidate_email=email,
        candidate_phone=phone,
        candidate_location=location,
        cv_text=cv_text,
        overall_score=score,
        weak_points=weak_points,
        matches=[m.model_dump() for m in matches],
    )
    db.add(app_row)
    db.commit()

    return CvEvaluationResponse(
        application_id=app_row.id,
        criteria_id=criteria.id,
        role_title=criteria.role_title,
        candidate_name=app_row.candidate_name,
        overall_score=score,
        weak_points=weak_points,
        matches=matches,
    )