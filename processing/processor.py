from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List, Dict

from jira_monitor.core.actions.registry import ACTIONS
from jira_monitor.core.context.base import BaseIssueContext
from jira_monitor.db.state_async import StateStore, LockManager
from jira_monitor.processing.registry import resolve_handler

logger = logging.getLogger(__name__)


@dataclass
class ProcessResult:
    result: str  # 'skipped' | 'processed' | 'failed'
    actions: Optional[List[Dict]] = None
    error: Optional[str] = None


class Processor:
    """Один на всё. Роутинг по реестру хэндлеров."""

    def __init__(self, state: StateStore, locks: LockManager):
        self.state = state
        self.locks = locks

    @staticmethod
    def _parse_jira_dt(s: str) -> datetime:
        for fmt in ("%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%dT%H:%M:%S%z"):
            try:
                from datetime import datetime as dt
                return dt.strptime(s, fmt)
            except ValueError:
                pass
        raise ValueError(f"Bad Jira datetime: {s}")

    async def process(self, issue: dict) -> ProcessResult:
        base = BaseIssueContext.from_issue(issue)

        logger.debug("route: key=%s project=%s type=%s", base.key, base.project_key, base.issue_type)

        project = base.project_key
        issue_type = base.issue_type

        handler = resolve_handler(project, issue_type, issue)
        if not handler:
            logger.debug("No handler for %s (%s)", base.key, issue_type)
            return ProcessResult(result="skipped")

        # дешёвый гард
        if hasattr(handler, "precheck") and not handler.precheck(base):
            return ProcessResult(result="skipped")

        # подпись только из входных полей (без LDAP)
        signature = handler.signature(issue, base)
        issue_updated = self._parse_jira_dt(issue["fields"]["updated"])

        # эксклюзивная обработка по ключу
        async with self.locks.exclusive(base.key) as locked:
            if not locked:
                logger.debug(f"skipped because not locked for {base.key}")
                return ProcessResult(result="skipped")

            if not await self.state.should_process(base.key, signature, issue_updated):
                await self.state.commit_skip(
                    issue_key=base.key,
                    signature=signature,
                    issue_updated=issue_updated,
                    reason="same_signature_no_new_update"
                )
                logger.debug(f"skipped because guard for {base.key}")
                return ProcessResult(result="skipped")

            try:

                context = await asyncio.to_thread(handler.build_context, issue)
                actions = await asyncio.to_thread(handler.analyze, context) or []

                if actions:
                    for act in actions:
                        action = ACTIONS.get(act["type"])
                        if action:
                            await action.execute(base.key, act["value"])
                            logger.debug(f"Выполняем {action} для {base.key}")

                else:
                    logger.debug(f"Нет actions у {base.key}")

                await self.state.commit_success(
                    issue_key=base.key,
                    signature=signature,
                    issue_updated=issue_updated,
                    actions=actions if actions else None
                )
                return ProcessResult(result="processed", actions=actions)

            except Exception as e:
                await self.state.commit_failure(
                    issue_key=base.key,
                    signature=signature,
                    issue_updated=issue_updated,
                    error=str(e)
                )
                logger.exception("Processing failed for %s", base.key)
                return ProcessResult(result="failed", error=str(e))
