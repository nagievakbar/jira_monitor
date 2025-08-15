import logging
from typing import Callable, Dict

from jira_monitor.core.context.types.sbms import SBMSContext
from jira_monitor.constants.fields import FIELDS

logger = logging.getLogger(__name__)


def build_change_payload(type_id: str, context: SBMSContext) -> dict:
    """
    Вызывает нужную функцию генерации payload по type_id.
    Если type_id не найден — используется fallback.
    """

    builder = DISPATCH.get(type_id, build_fallback_payload)
    return builder(context)


# === Генераторы payload'ов для каждого типа запроса ===

def build_create_new_user(context: SBMSContext) -> dict:
    """
    Payload для типа 'create_new_user'.
    Использует manager и user.
    """

    return {
        "fields": {
            # f"{FIELDS.FUNCTIONAL_CLASSIFICATION.id}": {"id": FIELDS.FUNCTIONAL_CLASSIFICATION.choices.PERSONAL_DATA},
            f"{FIELDS.USERS.id}": context.users,
            f"{FIELDS.APPROVERS.id}": context.approvers,
        }  # ,
        # "update": {
        #     "comment": [
        #         {
        #             "add": {
        #                 "body": context.comment,
        #                 "visibility": {
        #                     "type": "role",
        #                     "value": "Developers"
        #                 }
        #             }
        #         }
        #     ]
        # }
    }


def build_change_access_level(context: SBMSContext) -> dict:
    """
    Payload для типа 'New report request'.
    """
    return {
        "fields": {
            f"{FIELDS.FUNCTIONAL_CLASSIFICATION.id}": {"id": FIELDS.FUNCTIONAL_CLASSIFICATION.choices.PERSONAL_DATA},
            f"{FIELDS.USERS.id}": context.users,
            f"{FIELDS.APPROVERS.id}": context.approvers,
        }
        # "update": {
        #     "comment": [
        #         {
        #             "add": {
        #                 "body": context.comment,
        #                 "visibility": {
        #                     "type": "role",
        #                     "value": "Developers"
        #                 }
        #             }
        #         }
        #     ]
        # }
    }


def build_fallback_payload() -> dict:
    """
    Payload по умолчанию, если type_id не поддерживается.
    """
    return {
        "fields": {
            "labels": ["unsupported_type"],
            "description": "Тип заявки не поддерживается"
        }
    }


# === Таблица диспетчеризации ===

DISPATCH: Dict[str, Callable[[SBMSContext], dict]] = {
    FIELDS.TYPE_OF_REQUEST.choices.CREATE_NEW_USER: build_create_new_user,
    FIELDS.TYPE_OF_REQUEST.choices.CHANGE_ACCESS_LEVEL: build_change_access_level,
}
