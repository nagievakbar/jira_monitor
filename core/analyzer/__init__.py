from jira_monitor.core.analyzer.default import DefaultAnalyzer
from jira_monitor.core.analyzer.proj_crtp.crtp import CrtpAnalyzer

_ANALYZERS = {
    "CRTP": CrtpAnalyzer(),
    # Добавляй другие проекты здесь
}


def get_analyzer(project_key: str):
    return _ANALYZERS.get(project_key.upper(), DefaultAnalyzer())
