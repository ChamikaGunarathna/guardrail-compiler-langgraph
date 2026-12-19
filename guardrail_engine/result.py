from pydantic import BaseModel
from typing import Literal, List


Action = Literal["ALLOW", "WARN", "BLOCK", "REQUIRE_CONFIRMATION"]


class GuardrailResult(BaseModel):
    action: Action
    summary: str
    violated_rules: List[str] = []
