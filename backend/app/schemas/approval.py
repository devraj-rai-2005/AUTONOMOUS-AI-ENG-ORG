from typing import Optional
from pydantic import BaseModel, Field
from app.engine.state import HumanDecision


class ApprovalSubmissionRequest(BaseModel):
    decision: HumanDecision = Field(..., description="approved, rejected, or changes_requested")
    feedback: Optional[str] = Field("", description="Guidance or required changes if rejected/modified")