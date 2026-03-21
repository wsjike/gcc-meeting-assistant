"""
GCC Meeting Assistant - 配置文件

Author: maxbay
Email: xcbai25@stu.pku.edu.cn
"""
import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class Config:
    """应用配置"""
    
    # LLM 配置
    llm_provider: str = "openai"  # openai, anthropic, local
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    llm_model: str = "gpt-3.5-turbo"
    
    # 存储配置
    data_dir: str = "data"
    database_path: str = "data/meetings.db"
    
    # 输出配置
    output_format: str = "markdown"  # markdown, json, html
    
    # GitHub 配置
    github_token: Optional[str] = None
    github_repo: Optional[str] = None
    
    # 通知配置
    discord_webhook: Optional[str] = None
    telegram_bot_token: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    
    # 提醒配置
    reminder_check_interval: int = 3600  # 秒
    default_reminder_days: int = 1  # 提前1天提醒
    
    @classmethod
    def from_env(cls) -> "Config":
        """从环境变量加载配置"""
        return cls(
            llm_provider=os.getenv("LLM_PROVIDER", "openai"),
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
            llm_model=os.getenv("LLM_MODEL", "gpt-3.5-turbo"),
            data_dir=os.getenv("DATA_DIR", "data"),
            database_path=os.getenv("DATABASE_PATH", "data/meetings.db"),
            output_format=os.getenv("OUTPUT_FORMAT", "markdown"),
            github_token=os.getenv("GITHUB_TOKEN"),
            github_repo=os.getenv("GITHUB_REPO"),
            discord_webhook=os.getenv("DISCORD_WEBHOOK"),
            telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN"),
            telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID"),
        )
    
    def ensure_dirs(self):
        """确保目录存在"""
        os.makedirs(self.data_dir, exist_ok=True)


# 全局配置实例
config = Config.from_env()
