from jira_monitor.core.actions.base import BaseAction
from jira_monitor.clients.jira_client import add_comment


class CommentAction(BaseAction):
    async def execute(self, issue_key: str, value: str):
        await add_comment(issue_key, value, "Developers")
        self.log("comment", issue_key, value)
