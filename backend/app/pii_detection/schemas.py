from pydantic import BaseModel, Field


class AiFinding(BaseModel):
    text: str
    category: str
    sensitivity: str
    confidence: float = Field(ge=0, le=1)
    reason: str
    recommended_action: str
    legal_basis_hint: str = ""
    requires_human_review: bool = True


class AiResponse(BaseModel):
    findings: list[AiFinding] = Field(default_factory=list)
