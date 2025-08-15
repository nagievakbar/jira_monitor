import logging
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class BaseAction(ABC):
    @abstractmethod
    async def execute(self, issue_key: str, value: str | dict):
        ...

    def log(self, action_type: str, issue_key: str, value: str | dict):
        logger.info(f"{action_type.upper()} → {issue_key} ← {value}")
