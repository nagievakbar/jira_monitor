from jira_monitor.core.actions.base import BaseAction
from jira_monitor.clients.jira_client import change_issue


class ChangeAction(BaseAction):
    async def execute(self, issue_key: str, value: dict):
        self.log("change", issue_key, value)
        await change_issue(issue_key, value)
