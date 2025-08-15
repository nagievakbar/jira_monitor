from pydantic_settings import BaseSettings
from pydantic import Field, field_validator


class Settings(BaseSettings):
    jira_url: str = Field(..., env="JIRA_URL")
    jira_user: str = Field(..., env="JIRA_USER")
    jira_pass: str = Field(..., env="JIRA_PASS")
    threshold_size: int = Field(default=100, env="THRESHOLD_SIZE")
    threshold_time: int = Field(default=300, env="THRESHOLD_TIME")
    project_keys: list[str] = Field(default=["CRTP"], env="PROJECT_KEYS")  # через запятую
    poll_interval: int = Field(default=300, env="POLL_INTERVAL")
    max_concurrent_tasks: int = Field(default=5, env="MAX_CONCURRENT_TASKS")
    ldap_server: str = Field(..., env="LDAP_SERVER")
    ldap_base_dn: str = Field(..., env="LDAP_BASE_DN")
    ldap_user: str = Field(..., env="LDAP_USER")
    ldap_password: str = Field(..., env="LDAP_PASSWORD")
    log_level: str = Field(default='INFO', env="LOG_LEVEL")
    postgres_dsn: str = Field(..., env="POSTGRES_DSN")
    db_schema: str = Field(default="public", env="DB_SCHEMA")
    mandatory_approvers: list[str] = Field(default_factory=list, env="MANDATORY_APPROVERS")
    write_history_on_skip: bool = Field(default=False, env="WRITE_HISTORY_ON_SKIP")

    @field_validator("mandatory_approvers", mode="before")
    @classmethod
    def _parse_csv(cls, v):
        # позволяет задавать MANDATORY_APPROVERS="login1,login2,login3"
        if isinstance(v, str):
            return [x.strip() for x in v.split(",") if x.strip()]
        return v

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
