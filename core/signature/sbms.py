from __future__ import annotations

import hashlib
import json
from typing import Dict, List

from jira_monitor.constants.fields import FIELDS
from jira_monitor.core.context.base import BaseIssueContext


def _safe_type_of_request_id(fields: Dict) -> str | None:
    tr = fields.get(FIELDS.TYPE_OF_REQUEST.id)
    return (tr or {}).get("id") or (tr or {}).get("value")


def _requested_user_names(fields: Dict) -> List[str]:
    arr = fields.get(FIELDS.REQUESTED_USERS.id) or []
    names = [u.get("name") for u in arr if isinstance(u, dict) and u.get("name")]
    return sorted(set(n.strip() for n in names if n))


def compute_sbms_input_signature(issue: Dict, base: BaseIssueContext) -> str:
    fields = issue["fields"]
    payload = {
        "key": base.key,
        "status": base.status,
        "type_of_request_id": _safe_type_of_request_id(fields),
        "requested_users": _requested_user_names(fields),
    }
    blob = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()
