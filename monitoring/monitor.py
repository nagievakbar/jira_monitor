import asyncio
from datetime import datetime
import logging

from jira_monitor.config.settings import settings

logger = logging.getLogger(__name__)


async def queue_monitor(
        queue: asyncio.Queue,
        counter: dict,
        stop_event: asyncio.Event,
        threshold_size: int = settings.threshold_size,
        threshold_time: int = settings.threshold_time
):
    try:
        last_warning_time = None
        last_activity = datetime.utcnow()

        while not stop_event.is_set():
            size = queue.qsize()
            processed = counter.get("processed", 0)
            last_action = counter.get("last_action")

            logger.info(f"В очереди: {size}, обработано: {processed}")

            now = datetime.utcnow()

            # проверка активности
            if last_action:
                last_activity = last_action

            # если очередь большая и давно не было активности
            if size > threshold_size and (now - last_activity).total_seconds() > threshold_time:
                if not last_warning_time or (now - last_warning_time).total_seconds() > 300:
                    logger.warning(
                        f"Возможная перегрузка: в очереди {size} задач, нет обработки {threshold_time // 60} мин"
                    )
                    last_warning_time = now

            await asyncio.sleep(60)
    except asyncio.CancelledError:
        logger.info("Остановлен по запросу")
