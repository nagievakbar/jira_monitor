from __future__ import annotations

import logging
from typing import Dict, Tuple, Optional

logger = logging.getLogger(__name__)


# типы интерфейса хэндлера
class Handler:
    def __init__(self, *, precheck, signature, build_context, analyze):
        self.precheck = precheck  # (BaseIssueContext) -> bool
        self.signature = signature  # (issue, base) -> str
        self.build_context = build_context  # (issue) -> SpecializedContext
        self.analyze = analyze  # (context) -> list[dict]


_REGISTRY: Dict[Tuple[str, str], Handler] = {}


def register(project_key: str, issue_type: str, handler: Handler):
    _REGISTRY[(project_key, issue_type)] = handler


def resolve_handler(project_key: str, issue_type: str, issue: dict) -> Optional[Handler]:
    # 1) точное совпадение
    h = _REGISTRY.get((project_key, issue_type))
    if h:
        return h
    # 2) проект-специфические эвристики (пример SBMS по полю type_of_request)
    from jira_monitor.constants.fields import FIELDS
    fields = issue.get("fields", {})
    if project_key == "CRTP" and fields.get(FIELDS.TYPE_OF_REQUEST.id):
        return _REGISTRY.get((project_key, "SBMS"))
    return None
