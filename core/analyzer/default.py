from jira_monitor.core.analyzer.base import BaseAnalyzer


class DefaultAnalyzer(BaseAnalyzer):
    def analyze(self, issue: dict) -> list[dict]:
        actions = []
        fields = issue.get("fields", {})
        priority = fields.get("priority", {}).get("name")
        status = fields.get("status", {}).get("name")

        if priority == "High" and status == "Open":
            actions.append({"type": "status", "value": "In Progress"})

        return actions
