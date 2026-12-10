# This Python file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey
import string
from datetime import datetime, timedelta, timezone
from typing import Annotated

from pydantic import BaseModel, Field, WithJsonSchema, field_serializer, field_validator

from tasks.Restart.config_scheduler import RestartScheduler
from tasks.Component.config_base import ConfigBase, DateTime, MultiLine


class HarvestConfig(BaseModel):
    # 默认启用
    enable: bool = Field(default=True, description='harvest_enable_help')
    # 庭院事务
    enable_courtyard_affairs: bool = Field(default=True)
    # 永久勾玉卡
    enable_jade: bool = Field(default=True)
    # 签到
    enable_sign: bool = Field(default=True)
    # 999天的签到福袋
    enable_sign_999: bool = Field(default=True)
    # 邮件
    enable_mail: bool = Field(default=True)
    # 御魂加成
    enable_soul: bool = Field(default=True)
    # 体力
    enable_ap: bool = Field(default=True)


def beijing_now() -> datetime:
    return datetime.now(timezone(timedelta(hours=8))).replace(tzinfo=None, microsecond=0)


class TasksReset(BaseModel):
    reset_task_datetime_enable: bool = Field(default=False, description='reset_task_datetime_enable_help')
    reset_task_datetime: Annotated[DateTime | None, WithJsonSchema({'type': 'date_time'})] = Field(
        default=None, description='rest_task_datetime_help',
    )

    @field_validator('reset_task_datetime', mode='before')
    @classmethod
    def migrate_fixed_default(cls, value):
        if value in ('2023-01-01 00:00:00', '2023-01-01T00:00:00', datetime(2023, 1, 1)):
            return None
        return value

    @field_serializer('reset_task_datetime')
    def serialize_reset_time(self, value, info):
        if value is None and info.context and info.context.get('display_reset_time'):
            value = beijing_now()
        return value.strftime('%Y-%m-%d %H:%M:%S') if value is not None else None

    @field_serializer('reset_task_datetime_enable')
    def serialize_reset_action(self, value, info):
        return False if info.context and info.context.get('display_reset_time') else value


class LoginCharacterConfig(BaseModel):
    # 同账号同服务器多个角色时,需要登录的角色名/服务器名
    character: str = Field(default="")


class Restart(ConfigBase):
    scheduler: RestartScheduler = Field(default_factory=RestartScheduler)
    tasks_config_reset: TasksReset = Field(default_factory=TasksReset)
    harvest_config: HarvestConfig = Field(default_factory=HarvestConfig)
    login_character_config: LoginCharacterConfig = Field(default_factory=LoginCharacterConfig)
