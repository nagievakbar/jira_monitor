from __future__ import annotations

import logging
from jira_monitor.processing.registry import Handler, register
from jira_monitor.core.context.base import BaseIssueContext
from jira_monitor.core.context.types.sbms import SBMSContext
from jira_monitor.core.analyzer.proj_crtp.sbms import SBMSAnalyzer
from jira_monitor.core.signature.sbms import compute_sbms_input_signature

analyzer = SBMSAnalyzer()
logger = logging.getLogger(__name__)


def _precheck(base: BaseIssueContext) -> bool:
    if base.key != "CRTP-16203" and base.status in ("Waiting for Approve", "В работе"):
        logger.debug("SBMS precheck: skip %s with status %s", base.key, base.status)
        return False
    return True


def _signature(issue: dict, base: BaseIssueContext) -> str:
    return compute_sbms_input_signature(issue, base)


def _build_context(issue: dict) -> SBMSContext:
    return SBMSContext.from_issue(issue)


def _analyze(context: SBMSContext):
    return analyzer.analyze(context)


# регистрируем
register("CRTP", "SBMS", Handler(
    precheck=_precheck,
    signature=_signature,
    build_context=_build_context,
    analyze=_analyze
))
