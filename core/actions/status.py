from jira_monitor.core.actions.base import BaseAction
from jira_monitor.clients.jira_client import transition_issue


class StatusAction(BaseAction):
    async def execute(self, issue_key: str, value: str):
        # Здесь value — это статус или transition_id
        await transition_issue(issue_key, value)
        self.log("status", issue_key, value)
