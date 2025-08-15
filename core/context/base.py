from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Optional


@dataclass(slots=True)
class BaseIssueContext:
    """Общий минимальный контракт для всех задач."""
    issue: dict
    key: str
    project_key: str
    issue_type: str
    reporter: str
    status: str

    # опционально: если у некоторых типов это базовая штука
    request_type_id: Optional[str] = None

    # универсальный безопасный доступ к кастом-полям
    def cf(self, field_id: str, default: Any = None) -> Any:
        return self.issue.get("fields", {}).get(field_id, default)

    @classmethod
    def from_issue(cls, issue: dict) -> "BaseIssueContext":
        fields = issue["fields"]
        return cls(
            issue=issue,
            key=issue["key"],
            project_key=issue["key"].split("-")[0],
            issue_type=fields["issuetype"]["name"],
            reporter=fields["reporter"]["name"],
            status=fields["status"]["name"],
            request_type_id=str((fields.get("customfield_18570") or {}).get("id") or "") or None,
        )
