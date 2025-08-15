from jira_monitor.core.analyzer.base import BaseAnalyzer
from jira_monitor.core.context.types.task import TaskContext


class TaskAnalyzer(BaseAnalyzer):
    def analyze(self, context: TaskContext) -> str | None:
        priority = context.issue["fields"].get("priority", {}).get("name")
        status = context.status
        if priority == "High" and status == "To Do":
            # actions.append({"type": "status", "value": "Close"})
            # actions.append({"type": "assign", "value": f"{reporter}"})
            return "In Progress"
        return None
