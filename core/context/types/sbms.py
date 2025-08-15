from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Optional, Iterable

from jira_monitor.core.context.base import BaseIssueContext
from jira_monitor.clients.ldap_client import get_ldap_client
from jira_monitor.constants.fields import FIELDS
from jira_monitor.config.settings import settings


def _uniq_names(items: Iterable[str]) -> List[str]:
    seen, out = set(), []
    for n in items:
        if n and n not in seen:
            seen.add(n)
            out.append(n)
    return out


def _as_name_dicts(names: Iterable[str]) -> List[Dict[str, str]]:
    return [{"name": n} for n in _uniq_names(names)]


def _extract_names_from_user_objs(objs: Iterable[Dict]) -> List[str]:
    out = []
    for u in objs or []:
        name = u.get("name")
        if name:
            out.append(name)
    return out


def _get_mandatory_from_settings() -> List[str]:
    """
    Берём обязательных аппруверов только из одного места: settings.mandatory_approvers.
    Поддержим 2 варианта, чтобы не падать:
    - list[str] (как и ожидается)
    - str "a,b,c" (если вдруг придёт строка из env) — аккуратно сплитим.
    """
    mand = settings.mandatory_approvers
    if mand is None:
        return []
    if isinstance(mand, str):
        return [x.strip() for x in mand.split(",") if x.strip()]
    if isinstance(mand, list):
        return [str(x).strip() for x in mand if str(x).strip()]
    return []


@dataclass(slots=True)
class SBMSContext(BaseIssueContext):
    """Контекст только для задач типа SBMS в проекте CRTP.
    Здесь объявляем только те поля, которые реально нужны SBMS.
    """
    type_of_request_id: Optional[str] = None
    users: List[Dict[str, str]] = None  # [{'name': 'login1'}, ...]
    approvers: List[Dict[str, str]] = None  # [{'name': 'manager1'}, ...]
    comment: str = None

    @classmethod
    def from_issue(cls, issue: dict) -> "SBMSContext":
        base = BaseIssueContext.from_issue(issue)
        fields = issue["fields"]

        # Тип запроса (берём id выбранного значения)
        type_of_request_id = None
        tr_raw = fields.get(FIELDS.TYPE_OF_REQUEST.id)
        if isinstance(tr_raw, dict):
            type_of_request_id = tr_raw.get("id") or tr_raw.get("value")

        # Requested users — читаем из customfield_14522 (мульти-пикер), забираем 'name'
        requested_users_raw = fields.get(FIELDS.REQUESTED_USERS.id) or []
        requested_user_names = _extract_names_from_user_objs(requested_users_raw)
        users_for_write = _as_name_dicts(requested_user_names)

        # Approvers = managers + senior_managers + mandatory (из settings)
        managers: List[str] = []
        senior_managers: List[str] = []
        if get_ldap_client and requested_user_names:
            ldap = get_ldap_client()

            # менеджеры сотрудников
            mgr_names: List[str] = []
            for uname in requested_user_names:
                try:
                    mgr = ldap.get_manager_for_user(uname)  # ожидается строка логина
                    if isinstance(mgr, dict):
                        mgr = mgr.get("name")
                    if isinstance(mgr, str) and mgr.strip():
                        mgr_names.append(mgr.strip())
                except Exception:
                    continue
            managers = _uniq_names(mgr_names)

            # сеньор-менеджеры (менеджеры менеджеров)
            sm_names: List[str] = []
            for mname in managers:
                try:
                    sm = ldap.get_manager_for_user(mname)
                    if isinstance(sm, dict):
                        sm = sm.get("name")
                    if isinstance(sm, str) and sm.strip() and sm != "Andrey.Shishkovsky@ucell.uz":
                        sm_names.append(sm.strip())
                except Exception:
                    continue
            senior_managers = _uniq_names(sm_names)

        mandatory = _get_mandatory_from_settings()  # список логинов
        approver_names = _uniq_names([*managers, *senior_managers, *mandatory])
        approvers_for_write = _as_name_dicts(approver_names)

        comment = f"Добрый день!\n {approver_names} прошу дать свою резолюцию путем нажатия кнопки " \
                  f"Approve/Reject\n {requested_user_names} прошу дать ознакомительный ответ путем нажатия кнопки " \
                  f"Agree. "

        return cls(
            issue=issue,
            key=base.key,
            project_key=base.project_key,
            issue_type=base.issue_type,
            reporter=base.reporter,
            status=base.status,
            request_type_id=base.request_type_id,
            type_of_request_id=type_of_request_id,
            users=users_for_write,
            approvers=approvers_for_write,
            comment=comment,
        )
