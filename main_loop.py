import asyncio
import logging
from datetime import datetime, timedelta

from jira_monitor.clients.jira_client import fetch_updated_issues
from jira_monitor.config.settings import settings
from jira_monitor.db.state_async import StateStore, LockManager, engine
from jira_monitor.monitoring.monitor import queue_monitor
from jira_monitor.processing.handlers import load_all_handlers
from jira_monitor.processing.processor import Processor

logger = logging.getLogger(__name__)

# Общие singletons
state = StateStore(engine)
locks = LockManager(engine)
processor = Processor(state, locks)


async def _issue_worker(queue: asyncio.Queue, worker_id: int, counter: dict):
    """Универсальный воркер: берёт задачи из очереди и обрабатывает через Processor."""
    while True:
        issue = await queue.get()
        try:
            result = await processor.process(issue)
            if result.result == "processed" and result.actions:
                counter["processed"] = counter.get("processed", 0) + 1
        except Exception:
            logger.exception("Worker #%s: ошибка обработки", worker_id)
        finally:
            queue.task_done()


async def main_loop(stop_event: asyncio.Event):
    # Инициализация схем БД (делаем внутри async-контекста)
    await state.ensure_schema()
    await state.sanity_check(logger)
    load_all_handlers()  # <<< очень важно: регистрация хэндлеров при старте

    logger.info(
        "Конфигурация загружена: projects=%s, poll_interval=%ss, deprecated_workers=%s",
        settings.project_keys, settings.poll_interval, settings.max_concurrent_tasks
    )

    queue: asyncio.Queue = asyncio.Queue()
    counter = {"processed": 0}

    # Монитор очереди (метрики/логирование)
    monitor_task = asyncio.create_task(queue_monitor(queue, counter, stop_event))

    # Пул воркеров
    workers = [
        asyncio.create_task(_issue_worker(queue, i + 1, counter))
        for i in range(settings.max_concurrent_tasks)
    ]
    logger.info("Очередь задач создана, запущено воркеров: %s", settings.max_concurrent_tasks)

    # Начальная граница опроса
    last_check = datetime.utcnow() - timedelta(seconds=settings.poll_interval)

    try:
        while not stop_event.is_set():
            logger.info("Опрос Jira начиная с %s (UTC)...", last_check.isoformat(timespec="seconds"))

            try:
                issues = await fetch_updated_issues(last_check)
            except Exception:
                logger.exception("Не удалось получить задачи из Jira (fetch_updated_issues)")
                issues = []

            logger.info("Найдено задач: %d", len(issues))

            for issue in issues:
                await queue.put(issue)

            # Сдвигаем watermark времени после публикации задач в очередь
            last_check = datetime.utcnow()

            # Ждём следующий тик либо остановку
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=settings.poll_interval)
            except asyncio.TimeoutError:
                # плановый тик
                pass

    finally:
        logger.info("Завершение: ждём обработку очереди...")
        # Дождаться, пока очередь опустеет
        await queue.join()

        logger.info("Отмена воркеров...")
        for task in workers:
            task.cancel()
        await asyncio.gather(*workers, return_exceptions=True)

        logger.info("Остановка мониторинга очереди...")
        monitor_task.cancel()
        await asyncio.gather(monitor_task, return_exceptions=True)

        logger.info("Основной цикл завершён.")
