"""应用配置：全部可由 .env / 环境变量覆盖。"""
import secrets
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings

_ROOT = Path(__file__).resolve().parents[2]
_DATA_DIR = _ROOT / "data"


def _default_secret() -> str:
    """开发默认密钥落盘随机生成，不再使用可预测的硬编码值。

    生产一律通过 .env / SECRET_KEY 注入；未注入时生成一次并持久化到
    data/secret.key（已被 .gitignore 排除），避免每次重启让所有令牌失效。
    """
    keyfile = _DATA_DIR / "secret.key"
    try:
        keyfile.parent.mkdir(parents=True, exist_ok=True)
        if not keyfile.exists():
            keyfile.write_text(secrets.token_urlsafe(48), encoding="utf-8")
        return keyfile.read_text(encoding="utf-8").strip()
    except OSError:
        return secrets.token_urlsafe(48)


class Settings(BaseSettings):
    app_name: str = "Hanpei ERP"
    # 开发默认 SQLite；Docker 部署时用 PostgreSQL（见 deploy/.env.example）
    database_url: str = "sqlite:///./data/erp.db"
    secret_key: str = Field(default_factory=_default_secret)
    # 首次初始化账号：一键部署脚本会写入随机值，未设置时保留开发默认值
    bootstrap_admin: str = "admin"
    bootstrap_password: str = "admin123"
    token_expire_minutes: int = 60 * 12
    cors_origins: str = "*"
    # 公司抬头（报价单 SELLER 区）
    company_name: str = "Beijing Hanpei International Trade Co., Ltd"
    company_country: str = "China"
    company_tel: str = "+86 13522862025"
    company_email: str = "1183315960@qq.com"
    company_contact: str = "Nick"

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()
