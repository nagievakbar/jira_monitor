from __future__ import annotations

import json
import re
from contextlib import asynccontextmanager
from datetime import datetime
from hashlib import sha256
from typing import Optional, List, Dict

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from jira_monitor.config.settings import settings

engine: AsyncEngine = create_async_engine(settings.postgres_dsn, echo=False)
Session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# --- helpers для безопасного включения имени схемы/таблицы ---
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _q_ident(name: str) -> str:
    if not _IDENT.match(name):
        raise ValueError(f"Invalid identifier: {name!r}")
    return f'"{name}"'  # простое безопасное квотирование


SCHEMA = settings.db_schema
SC = _q_ident(SCHEMA)  # "public" или другое

T_STATE = f'{SC}."jm_issue_state"'
T_HISTORY = f'{SC}."jm_issue_history"'

# --- DDL: по одной командe в строке ---
DDL_STATEMENTS = [
    # jm_issue_state
    """
    CREATE TABLE IF NOT EXISTS jm_issue_state (
      issue_key TEXT PRIMARY KEY,
      signature TEXT NOT NULL,
      issue_updated TIMESTAMPTZ NOT NULL,
      last_processed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      run_count INTEGER NOT NULL DEFAULT 1,
      last_result TEXT NOT NULL,
      last_error TEXT,
      last_actions JSONB
    )
    """,

    # jm_issue_history
    """
    CREATE TABLE IF NOT EXISTS jm_issue_history (
      id BIGSERIAL PRIMARY KEY,
      issue_key TEXT NOT NULL,
      signature TEXT NOT NULL,
      issue_updated TIMESTAMPTZ NOT NULL,
      processed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
      result TEXT NOT NULL,
      actions JSONB,
      error TEXT
    )
    """,
    # индексы — отдельными командами
    "CREATE INDEX IF NOT EXISTS jm_issue_history_issue_key_idx ON jm_issue_history(issue_key)",
    "CREATE INDEX IF NOT EXISTS jm_issue_history_dt_idx ON jm_issue_history(processed_at)",
]


def _lock_key(issue_key: str) -> int:
    return int.from_bytes(sha256(issue_key.encode()).digest()[:8], "big", signed=True)


class LockManager:
    def __init__(self, engine: AsyncEngine):
        self.engine = engine

    @asynccontextmanager
    async def exclusive(self, issue_key: str):
        conn = await self.engine.connect()
        ok = False
        try:
            ok = await conn.scalar(text("SELECT pg_try_advisory_lock(:k)"), {"k": _lock_key(issue_key)})
            yield ok
        finally:
            if ok:
                await conn.execute(text("SELECT pg_advisory_unlock(:k)"), {"k": _lock_key(issue_key)})
            await conn.close()


class StateStore:
    def __init__(self, engine: AsyncEngine):
        self.engine = engine

    async def ensure_schema(self):
        async with self.engine.begin() as conn:
            for stmt in DDL_STATEMENTS:
                # Удаляем финальные точки с запятой/пробелы — и исполняем по одной команде
                sql = stmt.strip().rstrip(";")
                if sql:
                    await conn.exec_driver_sql(sql)

    async def sanity_check(self, logger):
        async with self.engine.connect() as conn:
            db = await conn.scalar(text("SELECT current_database()"))
            user = await conn.scalar(text("SELECT current_user"))
            sp = await conn.scalar(text("SHOW search_path"))
            rows = (await conn.execute(text("""
                SELECT table_schema, table_name
                FROM information_schema.tables
                WHERE table_name in ('jm_issue_state','jm_issue_history')
                ORDER BY 1,2
            """))).all()
            logger.debug("DB sanity: database=%s, user=%s, search_path=%s, schema=%s, found=%s",
                         db, user, sp, settings.db_schema, rows)

    async def _get_state(self, issue_key: str):
        async with Session() as s:
            row = (await s.execute(
                text(f"SELECT signature, issue_updated FROM {T_STATE} WHERE issue_key=:k"),
                {"k": issue_key}
            )).first()
            return row if row else None

    async def should_process(self, issue_key: str, new_sig: str, new_updated: datetime) -> bool:
        row = await self._get_state(issue_key)
        if not row:
            return True
        old_sig, old_updated = row
        return not (new_sig == old_sig and new_updated <= old_updated)

    async def bump_run_count(self, issue_key: str):
        async with Session() as s:
            await s.execute(
                text(f"UPDATE {T_STATE} SET run_count=run_count+1 WHERE issue_key=:k"),
                {"k": issue_key},
            )
            await s.commit()

    async def commit_success(self, issue_key: str, signature: str, issue_updated: datetime,
                             actions: Optional[List[Dict]]):
        actions_json = json.dumps({"actions": actions}) if actions else None
        async with Session() as s:
            await s.execute(text(f"""
                INSERT INTO {T_HISTORY} (issue_key, signature, issue_updated, result, actions)
                VALUES (:k, :sig, :upd, :res, :act)
            """), {"k": issue_key, "sig": signature, "upd": issue_updated,
                   "res": "processed" if actions else "skipped_change", "act": actions_json})
            await s.execute(text(f"""
                INSERT INTO {T_STATE} (issue_key, signature, issue_updated, last_result, last_error, last_actions)
                VALUES (:k, :sig, :upd, 'processed', NULL, :act)
                ON CONFLICT (issue_key)
                DO UPDATE SET
                    signature = EXCLUDED.signature,
                    issue_updated = EXCLUDED.issue_updated,
                    last_processed_at = now(),
                    run_count = {T_STATE}.run_count + 1,
                    last_result = 'processed',
                    last_error = NULL,
                    last_actions = EXCLUDED.last_actions
            """), {"k": issue_key, "sig": signature, "upd": issue_updated, "act": actions_json})
            await s.commit()

    async def commit_failure(self, issue_key: str, signature: str, issue_updated: datetime, error: str):
        async with Session() as s:
            await s.execute(text(f"""
                INSERT INTO {T_HISTORY} (issue_key, signature, issue_updated, result, error)
                VALUES (:k, :sig, :upd, 'failed', :err)
            """), {"k": issue_key, "sig": signature, "upd": issue_updated, "err": error})
            await s.execute(text(f"""
                INSERT INTO {T_STATE} (issue_key, signature, issue_updated, last_result, last_error)
                VALUES (:k, :sig, :upd, 'failed', :err)
                ON CONFLICT (issue_key)
                DO UPDATE SET
                    signature = EXCLUDED.signature,
                    issue_updated = EXCLUDED.issue_updated,
                    last_processed_at = now(),
                    run_count = {T_STATE}.run_count + 1,
                    last_result = 'failed',
                    last_error = EXCLUDED.last_error
            """), {"k": issue_key, "sig": signature, "upd": issue_updated, "err": error})
            await s.commit()

    async def commit_skip(self,
                          issue_key: str,
                          signature: str,
                          issue_updated: datetime,
                          reason: str = "same_signature_no_new_update",
                          write_history: bool = settings.write_history_on_skip,
                          ):
        """
        Фиксируем 'скип' (ничего не делаем).
        - last_processed_at обновляем
        - run_count++
        - last_result='skipped'
        - при желании пишем строку в историю (result='skipped', error=reason)
        """
        async with Session() as s:
            if write_history:
                await s.execute(text(f"""
                    INSERT INTO {T_HISTORY} (issue_key, signature, issue_updated, result, error)
                    VALUES (:k, :sig, :upd, 'skipped', :err)
                """), {"k": issue_key, "sig": signature, "upd": issue_updated, "err": reason})

            await s.execute(text(f"""
                INSERT INTO {T_STATE} (issue_key, signature, issue_updated, last_result, last_error, last_actions)
                VALUES (:k, :sig, :upd, 'skipped', NULL, NULL)
                ON CONFLICT (issue_key)
                DO UPDATE SET
                    -- если вдруг из Jira прилетела более свежая updated, зафиксируем её
                    issue_updated = GREATEST({T_STATE}.issue_updated, EXCLUDED.issue_updated),
                    last_processed_at = now(),
                    run_count = {T_STATE}.run_count + 1,
                    last_result = 'skipped',
                    last_error = NULL
            """), {"k": issue_key, "sig": signature, "upd": issue_updated})
            await s.commit()
