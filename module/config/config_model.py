# This Python file uses the following encoding: utf-8
# @author runhey
# github https://github.com/runhey
from tasks.GuildActivityMonitor.config import GuildActivityMonitor
from typing import Dict, Any

import re
import inflection

from pathlib import Path
from pydantic import BaseModel, ValidationError, Field, PrivateAttr
from copy import deepcopy

from module.config.utils import *
from module.logger import logger

# 导入配置的Python文件
from tasks.Component.config_base import ConfigBase, TimeDelta
from tasks.Exploration.config import Exploration
from tasks.RyouToppa.config import RyouToppa
from tasks.Dokan.config import Dokan
from tasks.Script.config import Script
from tasks.Restart.config import Restart, TasksReset, beijing_now
from tasks.GlobalGame.config import GlobalGame
# 每日任务-----------------------------------------------------------------------------------------------------
from tasks.AreaBoss.config import AreaBoss
from tasks.ExperienceYoukai.config import ExperienceYoukai
from tasks.GoldYoukai.config import GoldYoukai
from tasks.Nian.config import Nian
from tasks.KekkaiUtilize.config import KekkaiUtilize
from tasks.KekkaiActivation.config import KekkaiActivation
from tasks.DemonEncounter.config import DemonEncounter
from tasks.DailyTrifles.config import DailyTrifles
from tasks.TalismanPass.config import TalismanPass
from tasks.Pets.config import Pets
from tasks.SoulsTidy.config import SoulsTidy
from tasks.Delegation.config import Delegation
from tasks.WantedQuests.config import WantedQuests
from tasks.Tako.config import Tako
from tasks.AutoCheckinBigGod.config import AutoCheckinBigGod
# ----------------------------------------------------------------------------------------------------------------------
from tasks.Orochi.config import Orochi
from tasks.OrochiMoans.config import OrochiMoans
from tasks.Sougenbi.config import Sougenbi
from tasks.FallenSun.config import FallenSun
from tasks.EternitySea.config import EternitySea
from tasks.SixRealms.config import SixRealms
from tasks.OtherWorldTwilight.config import OtherWorldTwilight
from tasks.RealmRaid.config import RealmRaid
from tasks.CollectiveMissions.config import CollectiveMissions
from tasks.Hunt.config import Hunt
from tasks.AbyssShadows.config import AbyssShadows
from tasks.GuildBanquet.config import GuildBanquet
from tasks.DemonRetreat.config import DemonRetreat
from tasks.GuildActivityMonitor.config import GuildActivityMonitor

# 这一部分是活动的配置-----------------------------------------------------------------------------------------------------
from tasks.ActivityShikigami.config import ActivityShikigami
from tasks.MetaDemon.config import MetaDemon
from tasks.FrogBoss.config import FrogBoss
from tasks.FloatParade.config import FloatParade
from tasks.Quiz.config import Quiz
from tasks.KittyShop.config import KittyShop
from tasks.DyeTrials.config import DyeTrials
from tasks.BudokaiTournament.config import BudokaiTournament
# ----------------------------------------------------------------------------------------------------------------------

# 肝帝专属---------------------------------------------------------------------------------------------------------------
from tasks.BondlingFairyland.config import BondlingFairyland
from tasks.EvoZone.config import EvoZone
from tasks.GoryouRealm.config import GoryouRealm
from tasks.Hyakkiyakou.config import Hyakkiyakou
from tasks.HeroTest.config import HeroTest
from tasks.FindJade.config import FindJade
from tasks.MemoryScrolls.config import MemoryScrolls
# ----------------------------------------------------------------------------------------------------------------------

# 每周任务---------------------------------------------------------------------------------------------------------------
from tasks.TrueOrochi.config import TrueOrochi
from tasks.RichMan.config import RichMan
from tasks.Secret.config import Secret
from tasks.WeeklyTrifles.config import WeeklyTrifles
from tasks.MysteryShop.config import MysteryShop
from tasks.Duel.config import Duel
# ----------------------------------------------------------------------------------------------------------------------

class ConfigConflictError(RuntimeError):
    """The config changed on disk and the edit cannot be merged safely."""


_LIST_IDENTITIES = {
    'invite_info_list': ('name',),
    'sup_account_list': ('account', 'svr', 'character'),
    'md_strategies': ('md_match_names',),
}

_INDEXED_LIST_COUNTS = {
    'invite_info_list': ('find_jade_config', 'invite_info_count'),
    'sup_account_list': ('find_jade_config', 'sup_account_count'),
    'md_strategies': ('meta_demon_config', 'md_strategy_count'),
}


class ConfigModel(ConfigBase):
    config_name: str = "oas"
    running_task: str = ''
    script: Script = Field(default_factory=Script)
    restart: Restart = Field(default_factory=Restart)
    global_game: GlobalGame = Field(default_factory=GlobalGame)

    # 这些是每日任务的
    area_boss: AreaBoss = Field(default_factory=AreaBoss)
    experience_youkai: ExperienceYoukai = Field(default_factory=ExperienceYoukai)
    gold_youkai: GoldYoukai = Field(default_factory=GoldYoukai)
    nian: Nian = Field(default_factory=Nian)
    realm_raid: RealmRaid = Field(default_factory=RealmRaid)
    ryou_toppa: RyouToppa = Field(default_factory=RyouToppa)
    kekkai_utilize: KekkaiUtilize = Field(default_factory=KekkaiUtilize)
    kekkai_activation: KekkaiActivation = Field(default_factory=KekkaiActivation)
    demon_encounter: DemonEncounter = Field(default_factory=DemonEncounter)
    daily_trifles: DailyTrifles = Field(default_factory=DailyTrifles)
    talisman_pass: TalismanPass = Field(default_factory=TalismanPass)
    pets: Pets = Field(default_factory=Pets)
    souls_tidy: SoulsTidy = Field(default_factory=SoulsTidy)
    delegation: Delegation = Field(default_factory=Delegation)
    exploration: Exploration = Field(default_factory=Exploration)
    wanted_quests: WantedQuests = Field(default_factory=WantedQuests)
    tako: Tako = Field(default_factory=Tako)
    auto_checkin_big_god: AutoCheckinBigGod = Field(default_factory=AutoCheckinBigGod)

    # 这些是刷御魂的
    orochi: Orochi = Field(default_factory=Orochi)
    orochi_moans: OrochiMoans = Field(default_factory=OrochiMoans)
    sougenbi: Sougenbi = Field(default_factory=Sougenbi)
    fallen_sun: FallenSun = Field(default_factory=FallenSun)
    eternity_sea: EternitySea = Field(default_factory=EternitySea)
    six_realms: SixRealms = Field(default_factory=SixRealms)
    other_world_twilight: OtherWorldTwilight = Field(default_factory=OtherWorldTwilight)

    # 这些是活动的
    activity_shikigami: ActivityShikigami = Field(default_factory=ActivityShikigami)
    meta_demon: MetaDemon = Field(default_factory=MetaDemon)
    frog_boss: FrogBoss = Field(default_factory=FrogBoss)
    float_parade: FloatParade = Field(default_factory=FloatParade)
    quiz: Quiz = Field(default_factory=Quiz)
    kitty_shop: KittyShop = Field(default_factory=KittyShop)
    dye_trials: DyeTrials = Field(default_factory=DyeTrials)

    # 这些是肝帝专属
    bondling_fairyland: BondlingFairyland = Field(default_factory=BondlingFairyland)
    evo_zone: EvoZone = Field(default_factory=EvoZone)
    goryou_realm: GoryouRealm = Field(default_factory=GoryouRealm)
    hyakkiyakou: Hyakkiyakou = Field(default_factory=Hyakkiyakou)
    hero_test: HeroTest = Field(default_factory=HeroTest)
    find_jade: FindJade = Field(default_factory=FindJade)
    memory_scrolls: MemoryScrolls = Field(default_factory=MemoryScrolls)

    # 这些是每周任务
    true_orochi: TrueOrochi = Field(default_factory=TrueOrochi)
    rich_man: RichMan = Field(default_factory=RichMan)
    secret: Secret = Field(default_factory=Secret)
    weekly_trifles: WeeklyTrifles = Field(default_factory=WeeklyTrifles)
    mystery_shop: MysteryShop = Field(default_factory=MysteryShop)
    duel: Duel = Field(default_factory=Duel)

    # 阴阳寮
    collective_missions: CollectiveMissions = Field(default_factory=CollectiveMissions)
    hunt: Hunt = Field(default_factory=Hunt)
    dokan: Dokan = Field(default_factory=Dokan)
    abyss_shadows: AbyssShadows = Field(default_factory=AbyssShadows)
    guild_banquet: GuildBanquet = Field(default_factory=GuildBanquet)
    demon_retreat: DemonRetreat = Field(default_factory=DemonRetreat)
    guild_activity_monitor: GuildActivityMonitor = Field(default_factory=GuildActivityMonitor)
    budokai_tournament: BudokaiTournament = Field(default_factory=BudokaiTournament)

    _saved_fields: dict = PrivateAttr(default_factory=dict)

    def __init__(self, config_name: str=None) -> None:
        """

        :param config_name:
        """
        if not config_name:
            super().__init__()
            return
        data = self.read_json(config_name)
        data["config_name"] = config_name
        super().__init__(**data)
        self._saved_fields = deepcopy(self.model_dump(exclude={'running_task'}))

    def __setattr__(self, key, value):
        """
        只要修改属性就会触发这个函数 自动保存
        :param key:
        :param value:
        :return:
        """
        super().__setattr__(key, value)
        if key != 'running_task':
            self.save()

    @staticmethod
    def read_json(config_name: str) -> dict:
        """
        读文件 没有额外操作
        :param config_name:  不带后缀
        :return:
        """
        return read_file(filepath_config(config_name))

    @staticmethod
    def write_json(config_name: str, data) -> None:
        """

        :param config_name: 不带后缀
        :param data:  字典而不是字符串
        :return:
        """
        write_file(filepath_config(config_name), data)

    def gui_args(self, task: str) -> str:
        """
        返回提供给gui显示的参数
        :param task: 输入的是任务的名称英文 如'Script' 或者是'script'都是可以的
        :return: 返回的是pydantic给我们结构化的输出的信息, 如果不能获取就返回空的str
        """
        task = convert_to_underscore(task)
        task_gui = getattr(self, task, None)
        if task_gui is None:
            logger.warning(f'{task} is no inexistence')
            return ''

        schema2 = task_gui.schema()
        if task == 'restart':
            reset_schema = schema2['$defs']['TasksReset']['properties']['reset_task_datetime']
            reset_schema['default'] = beijing_now().strftime('%Y-%m-%d %H:%M:%S')
        # https://github.com/pydantic/pydantic/discussions/5687
        if 'definitions' in schema2:
            if 'Scheduler' in schema2['definitions']:
                if 'properties' in schema2['definitions']['Scheduler']:
                    properties = schema2['definitions']['Scheduler']['properties']
                    if 'success_interval' in properties:
                        properties['success_interval']['type'] = 'string'
                    if 'failure_interval' in properties:
                        properties['failure_interval']['type'] = 'string'
        return json.dumps(schema2)

    def gui_task(self, task: str) -> str:
        """
        返回提供给gui显示的参数
        :param task:
        :return:
        """
        task_name = convert_to_underscore(task)
        task = getattr(self, task_name, None)
        if task is None:
            logger.warning(f'{task_name} is no inexistence')
            return ''
        return task.model_dump_json(context={'display_reset_time': True})

    def save(self) -> None:
        """

        :return:
        """
        current = self.model_dump(exclude={'running_task'})
        if current == self._saved_fields:
            return
        path = Path(filepath_config(self.config_name))
        path.parent.mkdir(parents=True, exist_ok=True)
        with FileLock(f"{path}.lock"):
            if path.exists():
                with path.open(encoding="utf-8") as stream:
                    latest = json.load(stream)
                self._merge_changed_fields(latest, self._saved_fields, current)
            else:
                latest = current
            with atomic_write(path, overwrite=True, encoding="utf-8", newline="") as stream:
                json.dump(latest, stream, indent=2, ensure_ascii=False, default=str)
        self._saved_fields = deepcopy(current)

    @staticmethod
    def _merge_changed_fields(latest, previous, current):
        indexed_keys = ConfigModel._merge_indexed_lists(latest, previous, current)
        for key, value in current.items():
            if key in indexed_keys:
                continue
            if key not in previous:
                latest[key] = value
            elif value == previous[key]:
                continue
            elif isinstance(value, dict) and isinstance(previous[key], dict):
                target = latest.get(key)
                if not isinstance(target, dict):
                    latest[key] = value
                else:
                    ConfigModel._merge_changed_fields(target, previous[key], value)
            elif isinstance(value, list) or isinstance(previous[key], list):
                ConfigModel._merge_list_field(latest, key, previous[key], value)
            else:
                latest[key] = value

    @staticmethod
    def _merge_indexed_lists(latest, previous, current):
        handled = set()
        for name in _LIST_IDENTITIES:
            prefix = f'{name}_'

            def indexed(mapping):
                keys = [key for key in mapping if key.startswith(prefix) and key[len(prefix):].isdigit()]
                return sorted(keys, key=lambda key: int(key[len(prefix):]))

            old_keys, new_keys = indexed(previous), indexed(current)
            if not old_keys and not new_keys:
                continue
            handled.update(new_keys)
            old_rows = [previous[key] for key in old_keys]
            new_rows = [current[key] for key in new_keys]
            if old_rows == new_rows:
                continue
            count_group, count_field = _INDEXED_LIST_COUNTS[name]
            previous_count = previous.get(count_group, {}).get(count_field, len(old_rows))
            disk_count = latest.get(count_group, {}).get(count_field, previous_count)
            if disk_count != previous_count:
                raise ConfigConflictError(f'Config list {name} was resized on disk; reload and retry')
            disk_keys = indexed(latest)
            disk_rows = [latest[key] for key in disk_keys] if disk_keys else latest.get(name, [])
            container = {name: disk_rows}
            ConfigModel._merge_list_field(container, name, old_rows, new_rows)
            for key in disk_keys:
                del latest[key]
            latest.pop(name, None)
            for index, row in enumerate(container[name], start=1):
                latest[f'{prefix}{index}'] = row
        return handled

    @staticmethod
    def _merge_list_field(latest, key, previous, current):
        if key not in latest:
            latest[key] = current
            return
        # Compare with the same representation that save() writes to disk.
        previous = json.loads(json.dumps(previous, default=str))
        current = json.loads(json.dumps(current, default=str))
        disk = latest[key]
        if disk == previous:
            latest[key] = current
            return
        if disk == current:
            return

        identity_fields = _LIST_IDENTITIES.get(key)
        if not identity_fields or not all(isinstance(rows, list) for rows in (previous, current, disk)):
            raise ConfigConflictError(f'Config list {key} changed on disk; reload and retry')

        def identities(rows):
            if any(not isinstance(row, dict) or any(not isinstance(row.get(field), str)
                   for field in identity_fields) for row in rows):
                return None
            return [tuple(row[field] for field in identity_fields) for row in rows]

        original_order = identities(previous)
        if (original_order is None or len(set(original_order)) != len(original_order)
                or identities(current) != original_order or identities(disk) != original_order):
            raise ConfigConflictError(f'Config list {key} changed on disk; reload and retry')

        for disk_row, old_row, new_row in zip(disk, previous, current):
            for field, value in new_row.items():
                if value != old_row.get(field) and disk_row.get(field) not in (old_row.get(field), value):
                    raise ConfigConflictError(f'Config list {key}.{field} changed on disk; reload and retry')
            ConfigModel._merge_changed_fields(disk_row, old_row, new_row)

    @staticmethod
    def type(key: str) -> str:
        """
        输入模型的键值，获取这个字段对象的类型 比如输入是orochi输出是Orochi
        :param key:
        :return:
        """
        field_type: str = str(ConfigModel.__annotations__[key])
        # return field_type
        if '.' in field_type:
            classname = field_type.split('.')[-1][:-2]
            return classname
        else:
            classname = re.findall(r"'([^']*)'", field_type)[0]
            return classname

    @staticmethod
    def deep_get(obj, keys: str, default=None):
        """
        递归获取模型的值
        :param obj:
        :param keys:
        :param default:
        :return:
        """
        if not isinstance(keys, list):
            keys = keys.split('.')
        value = obj
        try:
            for key in keys:
                value = getattr(value, key)
        except AttributeError:
            return default
        return value

    @staticmethod
    def deep_set(obj, keys: str, value) -> bool:
        if not isinstance(keys, list):
            keys = keys.split('.')
        current_obj = obj
        try:
            for key in keys[:-1]:
                current_obj = getattr(current_obj, key)
            setattr(current_obj, keys[-1], value)
            return True
        except (AttributeError, KeyError):
            return False

    # ----------------------------------- fastapi -----------------------------------
    def script_task(self, task: str) -> dict:
        """

        :param task: 同gui_args函数
        :return:
        """
        task = convert_to_underscore(task)
        task = getattr(self, task, None)
        if task is None:
            logger.warning(f'{task} is no inexistence')
            return {}

        def extract_groups(sch):
            # 从schema 中提取未解析的group的数据
            # properties = properties_groups(sch)
            results = {}
            properties = {}
            for key, value in sch["properties"].items():
                if 'items' in value:
                    properties[key] = re.search(r"/([^/]+)$", value['items']['$ref']).group(1)
                else:
                    properties[key] = re.search(r"/([^/]+)$", value['$ref']).group(1)

            for key, value in properties.items():
                results[key] = sch["$defs"][value]
            return results

        def merge_value(groups, jsons, definitions) -> list[dict]:
            # 将 groups的参数，同导出的json一起合并, 用于前端显示
            result = []
            for key, value in groups["properties"].items():
                # deal with exclude 
                if key in jsons and jsons[key] == 0xABCDEF:
                    continue

                item = {}
                item["name"] = key
                item["title"] = value["title"] if "title" in value else inflection.underscore(key)
                if "description" in value:
                    item["description"] = value["description"]
                item["default"] = value["default"]
                if key == 'reset_task_datetime':
                    item["default"] = beijing_now().strftime('%Y-%m-%d %H:%M:%S')
                item["value"] = jsons[key] if key in jsons else value["default"]
                item["type"] = value["type"] if "type" in value else "enum"
                if '$ref' in value:  # list
                    enum_key = re.search(r"/([^/]+)$", value['$ref']).group(1)
                    item["enumEnum"] = definitions[enum_key]["enum"]
                # if 'allOf' in value:
                #     enum_key = re.search(r"/([^/]+)$", value['allOf'][0]['$ref']).group(1)
                #     item["enumEnum"] = definitions[enum_key]["enum"]
                result.append(item)
            return result

        schema = task.model_json_schema()
        groups = extract_groups(schema)
        groups_value = groups.copy()

        result: dict[str, list] = {}
        for key, value in task.model_dump(context={'hide': True, 'display_reset_time': True}).items():
            if key not in groups:
                for group_name in groups.keys():
                    if group_name in key:
                        groups_value[key] = groups[group_name]
            result[key] = merge_value(groups_value[key], value, schema["$defs"])

        return result

    def script_set_arg(self, task: str, group: str, argument: str, value) -> bool:
        # 验证参数
        task = convert_to_underscore(task)
        group = convert_to_underscore(group)
        argument = convert_to_underscore(argument)
        reset_setting = task == 'restart' and group in {'tasks_config_reset', 'task_config'}
        if reset_setting and argument in {'reset_task_datetime', 'reset_task_datetime_enable'}:
            group = 'tasks_config_reset'

        # pandtic验证
        if isinstance(value, str) and len(value) == 8:
            try:
                value = datetime.strptime(value, '%H:%M:%S').time()
            except ValueError:
                pass
        if isinstance(value, str) and len(value) == 11:
            try:
                date_time = datetime.strptime(value, '%d %H:%M:%S')
                value = TimeDelta(days=date_time.day, hours=date_time.hour, minutes=date_time.minute, seconds=date_time.second)
            except ValueError:
                pass
        if isinstance(value, str) and len(value) == 19:
            try:
                value = datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                pass
        if isinstance(value, str) and value == 'true':
            value = True
        if isinstance(value, str) and value == 'false':
            value = False

        task_object = getattr(self, task, None)
        group_object = getattr(task_object, group, None)
        if group_object is None:  # deal list
            matchs = re.findall(r'\d+', group)
            index = int(matchs[-1]) - 1 if matchs else None
            task_object_list = list(dict(task_object))
            for k, v in dict(task_object).items():
                if k not in group:
                    continue
                group_object = v[index] if group_object is None else None
        argument_object = getattr(group_object, argument, None)

        if argument_object is None and not (reset_setting and argument == 'reset_task_datetime'):
            logger.error(f'Set arg {task}.{group}.{argument}.{value} failed')
            return False

        if reset_setting and argument == 'reset_task_datetime_enable' and value is True:
            self.reset_task_schedule()
            return True
        if reset_setting and argument == 'reset_task_datetime':
            try:
                value = TasksReset(reset_task_datetime=value or None).reset_task_datetime
            except ValidationError as e:
                logger.warning(str(e))
                return False

        # 桌面客户端「启动实例」按钮：点击置 True → 主进程直接拉起该配置的客户端
        # 实例，完成后改写 False 再走通用保存
        if (task == 'script' and group == 'desktop' and argument == 'launch_instance'
                and value is True):
            from module.device.method.desktop_impl import desktop_launch_instance
            desktop_launch_instance(self)
            value = False

        # 设置参数
        try:
            setattr(group_object, argument, value)
            self.save()  # 我是没有想到什么方法可以使得属性改变自动保存的
            logger.info(f'Set arg {self.config_name}.{task}.{group}.{argument}.{value}')
            return True
        except ConfigConflictError as e:
            setattr(group_object, argument, argument_object)
            logger.warning(str(e))
            return False
        except ValidationError as e:
            logger.error(e)
            return False

    def copy_script_task(self, task_name: str, source_task: BaseModel) -> bool:
        model_task_name = convert_to_underscore(task_name)
        try:
            setattr(self, model_task_name, source_task)
            self.save()
            logger.info(f'Copy task {model_task_name} success')
            return True
        except (ValidationError, ConfigConflictError) as e:
            logger.error(e)
            return False

    def copy_task_group(self, task_name: str, group_name: str, source_task: BaseModel) -> bool:
        model_task_name = convert_to_underscore(task_name)
        model_group_name = convert_to_underscore(group_name)
        task_object = getattr(self, model_task_name, None)
        if not task_object:
            return False
        source_group_obj = getattr(source_task, model_group_name, None)
        if not source_group_obj:
            return False
        try:
            setattr(task_object, model_group_name, source_group_obj)
            self.save()
            logger.info(f'Copy task group {model_task_name}.{model_group_name} success')
            return True
        except (ValidationError, ConfigConflictError) as e:
            logger.error(e)
            return False

    def reset_task_schedule(self) -> None:
        path = Path(filepath_config(self.config_name))
        task_names = [name for name, task in self.model_dump().items()
                      if isinstance(task, dict) and 'scheduler' in task]
        with FileLock(f'{path}.lock'):
            with path.open(encoding='utf-8') as stream:
                latest = json.load(stream)
            restart = latest.setdefault('restart', {})
            reset = restart.setdefault('tasks_config_reset', {})
            target = TasksReset.model_validate(reset).reset_task_datetime or beijing_now()
            next_run = target.strftime('%Y-%m-%d %H:%M:%S')
            for name in task_names:
                latest.setdefault(name, {}).setdefault('scheduler', {})['next_run'] = next_run
            reset['reset_task_datetime_enable'] = False
            with atomic_write(path, overwrite=True, encoding='utf-8', newline='') as stream:
                json.dump(latest, stream, indent=2, ensure_ascii=False)
        logger.info(f'Reset {len(task_names)} task schedules to {next_run} (Beijing time)')


if __name__ == "__main__":
    try:
        c = ConfigModel("oas1")
    except ValidationError as e:
        print(e)
        c = ConfigModel()

    print(c.script_task('GuildBanquet'))

