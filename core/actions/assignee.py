from jira_monitor.core.actions.base import BaseAction
from jira_monitor.clients.jira_client import assign_issue


class AssigneeAction(BaseAction):
    async def execute(self, issue_key: str, value: str):
        # value — логин пользователя или accountId
        await assign_issue(issue_key, value)
        self.log("assignee", issue_key, value)
