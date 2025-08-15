from ldap3 import Server, Connection, ALL, NTLM, SUBTREE
import logging

logger = logging.getLogger(__name__)


class LDAPClient:
    def __init__(self, server_url: str, base_dn: str, user: str, password: str):
        self.server_url = server_url
        self.base_dn = base_dn
        self.user = user
        self.password = password
        self._connection: Connection | None = None

    def connect(self):
        logger.info(f"Подключение к LDAP серверу: {self.server_url}")
        server = Server(self.server_url, get_info=ALL)
        self._connection = Connection(
            server,
            user=self.user,
            password=self.password,
            authentication=NTLM if '\\' in self.user else 'SIMPLE',
            auto_bind=True
        )

    def get_manager_for_user(self, email: str) -> str | None:
        logger.info(f"Поиск менеджера для пользователя с email: {email}")
        if not self._connection or not self._connection.bound:
            raise RuntimeError("LDAP соединение не установлено")

        # Шаг 1: найти пользователя по почте
        user_filter = f"(&(objectClass=person)(mail={email}))"
        self._connection.search(
            search_base=self.base_dn,
            search_filter=user_filter,
            attributes=['manager'],
            search_scope=SUBTREE
        )

        if not self._connection.entries:
            logger.warning(f"Пользователь с почтой {email} не найден в LDAP")
            return None

        manager_dn = self._connection.entries[0]['manager'].value
        if not manager_dn:
            logger.info(f"У пользователя {email} не указан руководитель")
            return None

        # Шаг 2: найти менеджера по DN и получить его mail
        self._connection.search(
            search_base=manager_dn,
            search_filter="(objectClass=person)",
            attributes=['mail', 'sAMAccountName', 'cn']
        )

        if not self._connection.entries:
            logger.warning(f"Руководитель {manager_dn} не найден")
            return None

        manager_entry = self._connection.entries[0]
        manager_mail = manager_entry['mail'].value
        manager_login = manager_entry['sAMAccountName'].value
        manager_cn = manager_entry['cn'].value

        # Возвращаем email или логин (в зависимости от нужд)
        return manager_mail or manager_login or manager_cn

    def close(self):
        if self._connection:
            logger.info("Закрытие соединения с LDAP")
            self._connection.unbind()
            self._connection = None


def init_ldap_client(config):
    global _ldap_instance
    _ldap_instance = LDAPClient(
        server_url=config.ldap_server,
        base_dn=config.ldap_base_dn,
        user=config.ldap_user,
        password=config.ldap_password,
    )
    _ldap_instance.connect()


def get_ldap_client() -> LDAPClient:
    if _ldap_instance is None:
        raise RuntimeError("LDAP клиент не инициализирован")
    return _ldap_instance
