import asyncio
import logging
import signal

from jira_monitor.clients.ldap_client import init_ldap_client
from jira_monitor.config.settings import settings
from jira_monitor.main_loop import main_loop

logger = logging.getLogger('jira_monitor.main')


def setup_signal_handlers(stop_event: asyncio.Event):
    def handle_signal(signum):
        logger.info(f"Получен сигнал завершения: {signal.Signals(signum).name}")
        stop_event.set()

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)
    logger.debug("Обработчики сигналов (SIGINT, SIGTERM) зарегистрированы")


async def run():
    logger.info("Запуск Jira Task Monitor...")
    init_ldap_client(settings)
    stop_event = asyncio.Event()
    setup_signal_handlers(stop_event)
    await main_loop(stop_event)


if __name__ == "__main__":
    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        logger.info("Прерывание с клавиатуры (Ctrl+C)")
