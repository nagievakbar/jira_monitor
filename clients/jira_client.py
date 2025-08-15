import base64
import logging
from datetime import datetime
from typing import Optional, Dict, Any, List

import httpx

from jira_monitor.config.settings import settings

logger = logging.getLogger(__name__)


def _basic_auth_header(user: Optional[str], token: Optional[str]) -> str:
    if not user or not token:
        raise RuntimeError("Jira creds are not configured (jira_user/jira_token).")
    raw = f"{user}:{token}".encode("utf-8")
    return "Basic " + base64.b64encode(raw).decode("ascii")


def _headers() -> Dict[str, str]:
    return {
        "Authorization": _basic_auth_header(getattr(settings, "jira_user", None),
                                            getattr(settings, "jira_pass", None)),
        "Accept": "application/json",
        "Content-Type": "application/json",
    }


def _base() -> str:
    return settings.jira_url.rstrip("/")


async def fetch_updated_issues(since_dt: datetime) -> List[dict]:
    """
    Забираем задачи по проектам из settings.project_keys, обновлённые с момента since_dt.
    Обязательно включаем нужные customfields.
    """
    jql = (
        f'project in ({",".join(settings.project_keys)}) '
        f'AND updated >= "{since_dt.strftime("%Y/%m/%d %H:%M")}"'
        f'AND status not in ("Closed","Waiting for Approve") '
    )
    url = f"{_base()}/rest/api/2/search"
    params = {"jql": jql, "maxResults": 50}

    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0), verify=False) as client:
        r = await client.get(url, headers=_headers(), params=params)
        try:
            r.raise_for_status()
        except Exception:
            logger.error("Jira search failed %s %s\nBody: %s", r.status_code, r.reason_phrase, r.text)
            raise
        data = r.json()
        issues = data.get("issues", [])
        logger.debug("fetch_updated_issues: got %d", len(issues))
        return issues


async def change_issue(issue_key: str, payload: Dict[str, Any]) -> None:
    """PUT /rest/api/2/issue/{key}"""
    url = f"{_base()}/rest/api/2/issue/{issue_key}"
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0), verify=False) as client:
        r = await client.put(url, headers=_headers(), json=payload)
        if r.status_code >= 300:
            logger.error("change_issue %s failed %s: %s", issue_key, r.status_code, r.text)
            r.raise_for_status()
        logger.debug("change_issue %s OK", issue_key)


async def transition_issue(issue_key: str, transition_id: str, fields: Optional[Dict[str, Any]] = None) -> None:
    """POST /rest/api/2/issue/{key}/transitions"""
    url = f"{_base()}/rest/api/2/issue/{issue_key}/transitions"
    body: Dict[str, Any] = {"transition": {"id": transition_id}}
    if fields:
        body["fields"] = fields
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0), verify=False) as client:
        r = await client.post(url, headers=_headers(), json=body)
        if r.status_code >= 300:
            logger.error("transition %s -> %s failed %s: %s", issue_key, transition_id, r.status_code, r.text)
            r.raise_for_status()
        logger.debug("transition %s -> %s OK", issue_key, transition_id)


async def add_comment(issue_key: str, body: str, visibility_role: Optional[str] = None) -> None:
    """POST /rest/api/2/issue/{key}/comment"""
    url = f"{_base()}/rest/api/2/issue/{issue_key}/comment"
    payload: Dict[str, Any] = {"body": body}
    if visibility_role:
        payload["visibility"] = {"type": "role", "value": visibility_role}
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0), verify=False) as client:
        r = await client.post(url, headers=_headers(), json=payload)
        if r.status_code >= 300:
            logger.error("add_comment %s failed %s: %s", issue_key, r.status_code, r.text)
            r.raise_for_status()
        logger.debug("add_comment %s OK", issue_key)


async def assign_issue(issue_key: str, assignee_name: str) -> None:
    """PUT /rest/api/2/issue/{key}/assignee — Jira Server: {'name': 'login'}"""
    url = f"{_base()}/rest/api/2/issue/{issue_key}/assignee"
    payload = {"name": assignee_name}
    async with httpx.AsyncClient(timeout=httpx.Timeout(30.0), verify=False) as client:
        r = await client.put(url, headers=_headers(), json=payload)
        if r.status_code >= 300:
            logger.error("assign_issue %s -> %s failed %s: %s", issue_key, assignee_name, r.status_code, r.text)
            r.raise_for_status()
        logger.debug("assign_issue %s -> %s OK", issue_key, assignee_name)
