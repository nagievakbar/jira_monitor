from __future__ import annotations
from typing import Type, Dict, Tuple

from jira_monitor.core.context.base import BaseIssueContext
from jira_monitor.core.context.types.sbms import SBMSContext
from jira_monitor.core.context.types.task import TaskContext

# Ключ: (PROJECT_KEY, IssueTypeName)
ContextKey = Tuple[str, str]
_CONTEXT_REGISTRY: Dict[ContextKey, Type[BaseIssueContext]] = {
    ("CRTP", "SBMS"): SBMSContext,
    ("CRTP", "Task"): TaskContext,
    # сюда легко добавлять новые пары
}


def build_context(issue: dict) -> BaseIssueContext:
    fields = issue["fields"]
    project_key = issue["key"].split("-")[0]
    issue_type = fields["issuetype"]["name"]

    ctx_cls = _CONTEXT_REGISTRY.get((project_key, issue_type))
    if ctx_cls is None:
        # Fallback: просто база, чтобы ничего не падало
        from jira_monitor.core.context.base import BaseIssueContext
        return BaseIssueContext.from_issue(issue)
    return ctx_cls.from_issue(issue)
