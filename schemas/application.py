from pydantic import BaseModel, Field


class CandidateInfo(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=200)
    email: str = Field(..., min_length=5, max_length=200)
    phone: str | None = Field(default=None, max_length=50)
    location: str | None = Field(default=None, max_length=120)


class CvSubmissionRequest(BaseModel):
    criteria_id: str = Field(..., min_length=1)
    candidate: CandidateInfo
    cv_text: str = Field(..., min_length=20)


class CriterionMatch(BaseModel):
    criterion: str
    category: str
    matched: bool
    confidence: float = Field(..., ge=0.0, le=1.0)
    evidence: str


class CvEvaluationResponse(BaseModel):
    application_id: str
    criteria_id: str
    role_title: str
    candidate_name: str
    overall_score: float = Field(..., ge=0.0, le=100.0)
    weak_points: list[str] = Field(default_factory=list)
    matches: list[CriterionMatch]