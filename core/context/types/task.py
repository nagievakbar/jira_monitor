from __future__ import annotations
from dataclasses import dataclass

from jira_monitor.core.context.base import BaseIssueContext


@dataclass(slots=True)
class TaskContext(BaseIssueContext):
    """Простой контекст для обычных задач (пример).
    Пока без кастомных полей — только базовые.
    """

    @classmethod
    def from_issue(cls, issue: dict) -> "TaskContext":
        base = BaseIssueContext.from_issue(issue)
        return cls(
            issue=issue,
            key=base.key,
            project_key=base.project_key,
            issue_type=base.issue_type,
            reporter=base.reporter,
            status=base.status,
            request_type_id=base.request_type_id,
        )
