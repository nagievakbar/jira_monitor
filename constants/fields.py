from dataclasses import dataclass
from enum import Enum
from typing import Type


# --- Enum для значений поля "Тип запроса" (customfield_18570) ---
class JiraCustomField18570(str, Enum):
    """Type of request (customfield_18570)"""
    CREATE_NEW_USER = "19880"
    CHANGE_ACCESS_LEVEL = "19881"
    CREATE_NEW_LEVEL = "19882"
    ADD_NEW_FUNCTIONALITY = "19883"
    CHANGE_SALE_POINT = "19884"
    ACCESS_BLOCKING = "19885"
    REMOVAL_NOT_ACTUAL_FUNCTIONAL = "19886"
    CORRECTION_OF_EXISTING_REPORTS = "19887"
    FORMING_NEW_FUNCTIONALITY = "19888"
    UPDATE_SBMS_ROLES = "19889"


# --- Enum для значений поля "Классификация функционала" (customfield_17883) ---
class JiraCustomField17883(str, Enum):
    """Классификация запрашиваемого функционала (customfield_17883)"""
    PERSONAL_DATA = "18914"      # A - Персональные данные, локация, платежи
    INTERNAL_DATA = "18915"      # B - Внутренние данные: начисления, MSISDN
    PUBLIC_DATA = "18916"        # C - Публичные данные


# --- Структура одного поля Jira ---
@dataclass(frozen=True)
class JiraFieldDefinition:
    id: str
    description: str


# --- Структура поля с выпадающими значениями (choices) ---
@dataclass(frozen=True)
class JiraFieldDefinitionWithChoices:
    id: str
    description: str
    choices: Type[Enum]


# --- Все используемые поля Jira в проекте ---
@dataclass(frozen=True)
class JiraFields:
    TYPE_OF_REQUEST: JiraFieldDefinitionWithChoices = JiraFieldDefinitionWithChoices(
        id="customfield_18570",
        description="Type of request",
        choices=JiraCustomField18570
    )

    FUNCTIONAL_CLASSIFICATION: JiraFieldDefinitionWithChoices = JiraFieldDefinitionWithChoices(
        id="customfield_17883",
        description="Классификация запрашиваемого функционала",
        choices=JiraCustomField17883
    )

    REQUESTED_USERS: JiraFieldDefinition = JiraFieldDefinition(
        id="customfield_14522",
        description="Requested Users (source, multi)"
    )

    USERS: JiraFieldDefinition = JiraFieldDefinition(
        id="customfield_11760",
        description="Users"
    )

    APPROVERS: JiraFieldDefinition = JiraFieldDefinition(
        id="customfield_11756",
        description="Approvers"
    )


# Экземпляр для использования
FIELDS = JiraFields()
