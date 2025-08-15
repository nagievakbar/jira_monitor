from jira_monitor.core.analyzer.base import BaseAnalyzer
from jira_monitor.core.analyzer.proj_crtp.sbms import SBMSAnalyzer
from jira_monitor.core.analyzer.proj_crtp.task import TaskAnalyzer
from jira_monitor.core.context.base import BaseIssueContext
from jira_monitor.core.context.factory import build_context


class CrtpAnalyzer(BaseAnalyzer):
    def __init__(self):
        self.type_map = {
            "SBMS": SBMSAnalyzer(),
            "Task": TaskAnalyzer(),
        }

    def analyze(self, issue: dict):
        # Сначала собираем ТОЛЬКО базовый контекст (дёшево)
        base = BaseIssueContext.from_issue(issue)

        # Определяем анализатор по типу задачи
        analyzer = self.type_map.get(base.issue_type)
        if not analyzer:
            return None

        # Только теперь создаём специализированный контекст и запускаем анализ
        context = build_context(issue)
        return analyzer.analyze(context)
