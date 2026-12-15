from typing import Literal
from pydantic import BaseModel, Field


SeniorityLevel = Literal["intern", "junior", "medior", "senior", "lead"]
WorkMode = Literal["remote", "hybrid", "onsite"]


class CriteriaCreateRequest(BaseModel):
    company_name: str = Field(..., min_length=1, max_length=200)
    role_title: str = Field(..., min_length=2, max_length=200)
    seniority_level: SeniorityLevel | None = None
    required_skills: list[str] = Field(..., min_length=1)
    nice_to_have: list[str] = Field(default_factory=list)
    min_years_experience: float | None = Field(default=None, ge=0, le=50)
    education: str | None = Field(default=None, max_length=200)
    languages: list[str] = Field(default_factory=list)
    work_mode: WorkMode | None = None
    location: str | None = Field(default=None, max_length=120)
    domain: str | None = Field(default=None, max_length=120)
    notes: str | None = Field(default=None, max_length=2000)


class CriteriaResponse(CriteriaCreateRequest):
    id: str