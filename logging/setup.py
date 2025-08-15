import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from jira_monitor.config.settings import settings


# Путь к директории логов
LOG_DIR = Path(__file__).resolve().parent.parent.parent / "logs"
LOG_FILE = LOG_DIR / "jira_monitor.log"
ERROR_LOG_FILE = LOG_DIR / "jira_monitor.error.log"

# Настройка главного логгера
main_logger = logging.getLogger()
main_logger.setLevel(settings.log_level)


# Формат логирования
formatter = logging.Formatter(
    fmt="%(asctime)s [%(levelname)s] %(name)s %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

# Обработчик с ротацией основного лога
file_handler = RotatingFileHandler(
    LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8"
)
file_handler.setFormatter(formatter)
file_handler.setLevel(settings.log_level)

# Обработчик ошибок в отдельный файл
error_handler = RotatingFileHandler(
    ERROR_LOG_FILE, maxBytes=2 * 1024 * 1024, backupCount=3, encoding="utf-8"
)
error_handler.setFormatter(formatter)
error_handler.setLevel(logging.ERROR)

# Обработчик для вывода в консоль (по желанию)
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)

# Подключение обработчиков, если ещё не настроены
if not main_logger.hasHandlers():
    main_logger.addHandler(file_handler)
    main_logger.addHandler(error_handler)
    main_logger.addHandler(console_handler)
    main_logger.propagate = False
