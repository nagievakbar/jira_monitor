import logging

from jira_monitor.core.analyzer.base import BaseAnalyzer
from jira_monitor.core.context.types.sbms import SBMSContext
from jira_monitor.core.payloads import sbms as sbms_payloads

logger = logging.getLogger(__name__)


class SBMSAnalyzer(BaseAnalyzer):

    def analyze(self, context: SBMSContext):
        actions: list[dict] = []

        logger.debug(f"Анализируется задача {context.key}")

        if context.status not in ("Waiting for Approve", "В работе"):
            payload = sbms_payloads.build_change_payload(context.type_of_request_id, context)
            actions.append({"type": "change", "value": payload})
        else:
            logger.debug(f"SBMS analyze: skip {context.key}")
        return actions
