from dataclasses import dataclass
from typing import Any


@dataclass
class Problem(Exception):
    status: int
    code: str
    message: str
    details: Any = None

    def envelope(self, request_id):
        result = {"code":self.code, "message":self.message, "request_id":request_id,
                  "retryable":self.status in {429,503}}
        if self.details is not None:
            result["details"] = self.details
        return {"error":result}


def missing():
    return Problem(404, "NOT_FOUND", "The requested resource was not found.")


def unavailable():
    return Problem(503, "DEPENDENCY_UNAVAILABLE", "A required local service is unavailable.")
