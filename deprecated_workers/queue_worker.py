import logging
from datetime import datetime

from jira_monitor.core.analyzer import get_analyzer
from jira_monitor.core.actions.registry import ACTIONS

logger = logging.getLogger(__name__)


async def process_issue_worker(queue, worker_id: int, counter: dict):
    logger.debug("Запуск фонового обработчика задач из очереди...")
    while True:
        issue = await queue.get()
        try:
            key = issue["key"]
            project = key.split("-")[0]
            analyzer = get_analyzer(project)

            logger.info(f"Воркер {worker_id} обрабатывает задачу {key} ({project})")
            actions = analyzer.analyze(issue)
            if actions:
                for act in actions:
                    action = ACTIONS.get(act["type"])
                    if action:
                        await action.execute(key, act["value"])
                        counter["processed"] += 1
                        counter["last_action"] = datetime.utcnow()
            else:
                logger.debug(f"Воркер {worker_id} Нет actions у {key}")
        except Exception as e:
            logger.error(f"[Воркер {worker_id}] Ошибка обработки задачи : {e.args}")
        finally:
            queue.task_done()
