#!/usr/bin/env python3
# -*- coding: utf-8 -*-


import platform
import re
import random
import time
import json
import os
import sys
import netifaces
from enum import IntFlag, IntEnum
from datetime import datetime
from concurrent.futures.thread import ThreadPoolExecutor
from typing import List, Dict, Optional, Set, Iterator, Type, TypeVar, Callable, Any, Generic, Iterable, Tuple
from base64 import b64decode, b64encode
import requests
import uvicorn
import typer
from docker.errors import APIError
from loguru import logger
from pydantic import BaseModel, Field
from fastapi import FastAPI, Query
from docker import APIClient
from apscheduler.executors.pool import ThreadPoolExecutor as ApsThreadPoolExecutor
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.job import Job
from paho.mqtt.client import Client
import numpy as np
import uuid
import asyncio
import psutil
import socket
# import logging
# import structlog
# from structlog import wrap_logger, PrintLogger
# from structlog.processors import JSONRenderer

VERSION = 'v1.0.0'
APP_NAME = 'deploy-agent'

# file = open('agent_log', 'w')
# log = wrap_logger(PrintLogger(file), processors=[JSONRenderer()])
# log = log.bind(user_name='arthur', id=42, verified=False)
# log.msg('logged_in')
# log.msg('changed_state', verified=True)
# file.close()

T = TypeVar('T')
logger.remove()
logger.add("/deploy-agent/agent.log", format="{time:YYYY-MM-DD at HH:mm:ss} | {level} | {message}",
           level="INFO", rotation="5 days", encoding="utf-8")

# logging.basicConfig(level=logging.DEBUG)
# logging.basicConfig(filename="agent.log", filemode="d", format="%(asctime)s-%(name)s-%(levelname)s-%(message)s",
#                     level=logging.INFO)

# === util ===


class Value(Generic[T]):

    def __init__(self, builder: Optional[Callable[[], T]] = None):
        self.__value: T = ...
        self.__builder: Optional[Callable[[], T]] = builder

    @property
    def val(self) -> T:
        if self.__value is ... and self.__builder is not None:
            self.__value = self.__builder()
        return self.__value

    @val.setter
    def val(self, t: T):
        self.__value = t

    def __getattr__(self, item):
        getattr(self.val, item)


def get_local_images() -> Set:
    images = (i['RepoTags'] for i in docker.val.images())
    images = (i[0] for i in images if i)
    images = (i for i in images if i != '<none>:<none>')
    return set(images)


def docker_pull(img, tag='latest'):
    logger.info(f'docker pull {img}:{tag}')
    for i in docker.val.pull(img, tag, stream=True, decode=True):
        logger.info(i)


def docker_pull_msg(p: 'Publish', img, tag='latest'):
    logger.info(f'docker pull {img}:{tag}')
    count = 0
    for i in docker.val.pull(img, tag, stream=True, decode=True):
        count += 1
        if count % 10 == 0:
            res_str = json.dumps(i, indent=2)
            res = json.loads(res_str)
            if res.get('status') == 'Downloading' or res.get('status') == 'Pull complete':
                report_progress_async(p, res)


def docker_pull_all(p: 'Publish', img, tag='latest'):
    local = img.replace('mogohub.tencentcloudcr.com', 'rosmaster:5000')
    if p.is_master:
        docker_pull_msg(p, img, tag)
    else:
        try:
            docker_pull_msg(p, local, tag)
            docker.val.tag(f'{local}:{tag}', img, tag)
        except (RuntimeError, APIError) as e:
            logger.info(f'{p.release_id} docker pull raise, e:{e}')
            docker_pull_msg(p, img, tag)
        except Exception as e:
            logger.info(f'{p.release_id} docker pull exception, e:{e}')
            docker_pull_msg(p, img, tag)


def docker_push(p: 'Publish', img, tag='latest'):
    local = img.replace('mogohub.tencentcloudcr.com', 'rosmaster:5000')
    if p.is_master:
        try:
            docker.val.tag(f'{img}:{tag}', local, tag)
            logger.info(f'docker push {local}:{tag}')
            count = 0
            for j in docker.val.push(local, tag, stream=True, decode=True):
                count += 1
                if count % 10 == 0:
                    logger.info(j)
                    res_str = json.dumps(j, indent=2)
                    res = json.loads(res_str)
                    if res.get('status') == 'Pushing' or res.get('status') == 'Push complete':
                        report_progress_async(p, res)
        except (RuntimeError, APIError) as e:
            logger.info(f'{p.release_id} docker push raise, e:{e}')
        except Exception as e:
            logger.info(f'{p.release_id} docker push exception, e:{e}')


def report_progress_async(p: 'Publish', s: str):
    pool.submit(report_progress, p, s)


def report_progress(p: 'Publish', s: str):
    """向服务端报告状态"""
    try:
        params = {'images': p.images, 'taskId': p.release_id, 'taskItemId': p.task_item_id, 'deviceNo': p.device_no,
                  'ip': conf.ip, 'time': time13(), 'stepResult': 30, 'stepMessage': '', 'progress': s}
        # res = retry_call(http.post, args=("http://mydeploy.zhidaoauto.com/api/pushServer/progress",),
        #                  kw={'json': params, 'timeout': (10, 10)}, n=2, delay=2).text
        logger.info('report_progress, param: {param}', param=json.dumps(params))
        processor.process_pub(f'{conf.pro_topic}/{conf.mac}', params)
        # logger.info(f'{p.release_id} report progress s:[{s}] , res:{res}')
    except Exception as e:
        logger.info(f'{p.release_id} report progress fail s:[{s}] , e:{e}')


def get_app_names() -> Set[str]:
    return set(os.listdir(apps_dir))


def time13():
    return int(time.time() * 1000)


def time_fmt(t: int or float):
    t = datetime.fromtimestamp(t / 1000) if t > 10000000000 else datetime.fromtimestamp(t)
    return t.strftime('%Y-%m-%d %H:%M:%S')


def find_docker_compose_cmd():
    cmd = os.popen('which docker-compose 2>&1').read().strip()
    if 'not found' in cmd:
        logger.info('install docker-compose')
        os.system('pip3 install docker-compose')
        cmd = os.popen('which docker-compose 2>&1').read().strip()
    return cmd


def get_mac() -> Optional[str]:
    """获取设备mac地址"""
    try:
        if 'linux' in sys.platform:
            ifs = set(netifaces.interfaces())
            if 'eth0' in ifs:
                return netifaces.ifaddresses('eth0')[netifaces.AF_LINK][0]['addr']
            else:
                return netifaces.ifaddresses('enp2s0')[netifaces.AF_LINK][0]['addr']
        else:
            return netifaces.ifaddresses('en0')[netifaces.AF_LINK][0]['addr']
    except Exception as e:
        logger.info('get device mac fail e={e}', e=e)
        return None


def get_mac_address():
    mac = uuid.UUID(int=uuid.getnode()).hex[-12:]
    return ":".join([mac[e:e + 2] for e in range(0, 11, 2)])


def get_mac_ipv4(ipv4: str):
    dic = psutil.net_if_addrs()
    for adapter in dic:
        adList = dic[adapter]
        ipAddr = ''
        macAddr = ''
        for addr in adList:
            if addr.family.name in {'AF_LINK', 'AF_PACKET'}:
                macAddr = addr.address
            elif addr.family.name in 'AF_INET':
                ipAddr = addr.address
        if ipAddr in ipv4:
            return macAddr
    return get_mac_address()


def get_host_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
    finally:
        s.close()
    return ip


def get_cpu_info():
    cpu_count = psutil.cpu_count(logical=False)  # 1代表单核CPU，2代表双核CPU
    xc_count = psutil.cpu_count()  # 线程数，如双核四线程
    cpu_percent = round((psutil.cpu_percent(1)), 2)  # cpu使用率
    return {'cpu_count': cpu_count, 'xc_count': xc_count, 'percent': cpu_percent}


def get_memory_info():
    G = 1024 * 1024 * 1024
    memory = psutil.virtual_memory()
    total_nc = round((float(memory.total) // G), 2)  # 总内存
    used_nc = round((float(memory.used) // G), 2)  # 已用内存
    free_nc = round((float(memory.free) // G), 2)  # 空闲内存
    percent_nc = round((float(memory.used) / float(memory.total) * 100), 2)  # 内存使用率
    # percent = round(memory.percent, 2)  # 内存使用率
    return {'total': total_nc, 'used': used_nc, 'percent': percent_nc}


def get_disk_info():
    G = 1024 * 1024 * 1024
    diskinfo = psutil.disk_usage('/')
    total_disk = round((float(diskinfo.total) // G), 2)
    used_disk = round((float(diskinfo.used) // G), 2)
    percent_disk = round(diskinfo.percent, 2)
    disk_info = (total_disk, used_disk, percent_disk)
    # 将字节转换成G
    # logger.info('%dG, 已使用: %dG, 未使用: %dG, 使用百分比:%d%%' % \
    #             (diskinfo.total // G, diskinfo.used // G, diskinfo.free // G, diskinfo.percent))
    # 获取硬盘分区
    # devs = psutil.disk_partitions()
    # for dev in devs:
    #     get_disk_info(dev.device)
    return {'total': total_disk, 'used': used_disk, 'percent': percent_disk}


def get_net_info():
    net = psutil.net_io_counters()
    recv = net.bytes_recv / 1024 / 1024
    sent = net.bytes_sent / 1024 / 1024
    return {'recv': recv, 'sent': sent}


# def get_disk_info():
#     list = psutil.disk_partitions()  # 磁盘列表
#     ilen = len(list)  # 磁盘分区个数
#     i = 0
#     retlist1 = []
#     retlist2 = []
#     disk_info_list = []
#     while i < ilen:
#         disk_info = psutil.disk_usage(list[i].device)
#         total_disk = round((float(disk_info.total) / 1024 / 1024 / 1024), 2)  # 总大小
#         used_disk = round((float(disk_info.used) / 1024 / 1024 / 1024), 2)  # 已用大小
#         free_disk = round((float(disk_info.free) / 1024 / 1024 / 1024), 2)  # 剩余大小
#         percent_disk = disk_info.percent
#
#         retlist1 = [i, list[i].device, total_disk, used_disk, free_disk, percent_disk]  # 序号，磁盘名称，
#         disk_info_list.append(retlist1)
#         i = i + 1
#
#     return disk_info_list


def get_ipaddr() -> Optional[str]:
    """获取设备ip地址"""
    try:
        if 'linux' in sys.platform:
            ifs = set(netifaces.interfaces())
            if 'eth0' in ifs:
                return netifaces.ifaddresses('eth0')[netifaces.AF_INET][0]['addr']
            else:
                return netifaces.ifaddresses('enp2s0')[netifaces.AF_INET][0]['addr']
        else:
            return netifaces.ifaddresses('en0')[netifaces.AF_INET][0]['addr']
    except Exception as e:
        logger.info('get device ipaddr fail e={e}', e=e)
        return None


def is_ros_master() -> Optional[str]:
    result: bool = False
    # ipaddr = get_ipaddr()
    ipaddr = get_host_ip()
    logger.info(f'get host ipaddr ={ipaddr}')
    hosts = "/etc/hosts"
    with open(hosts, 'r') as file:
        lines = file.readlines()
    for line in lines:
        if line.__contains__(ipaddr) and line[0] != "#":
            line = line.replace("\n", "")
            # 多个空格替换为一个
            line = ' '.join(line.split())
            # 按空格分隔
            line_arr = line.split(' ')
            # 数组为2说明是host
            if len(line_arr) == 2 and line_arr[1] == "rosmaster":
                logger.info('get hosts ipaddr line_arr={line_arr}', line_arr=line_arr)
                # 0是ip 1是域名
                result = True
    return result


def load_hosts() -> Optional[str]:
    hosts = "/etc/hosts"
    host_dict = {}
    with open(hosts, 'r') as file:
        lines = file.readlines()
    for line in lines:
        if line.__contains__("ros"):
            line = line.replace("\n", "")
            # 跳过注释
            if line[0] == "#":
                continue
            else:
                # 多个空格替换为一个
                line = ' '.join(line.split())
                # 按空格分隔
                line_arr = line.split(' ')
                # 数组为2说明是host
                if len(line_arr) == 2:
                    # 0是ip 1是域名
                    arg1 = line_arr[1]
                    arg0 = line_arr[0]
                    host_dict.setdefault(arg1, arg0)
    np.save('file.npy', host_dict)


def check_online() -> Optional[bool]:
    local_dict = np.load('file.npy', allow_pickle='TRUE').item()
    # dicts = list(local_dict.keys())
    dicts = list(local_dict.items())
    count = 0
    for i, j in dicts:
        if j == get_host_ip():
            count += 1
            continue
        url = f'http://{i}:3555/ping'
        try:
            resp = retry_call(http.get, args=(url,), kw={'timeout': (10, 10)}, n=1, delay=1)
            logger.debug(f'check_online() ping ros url: {url} , result: {resp}')
            if resp is None:
                return False
            res = resp.json()
            if res.get('code') == 0:
                count += 1
        except Exception as e:
            logger.warning(f'check_online() ping fail, e: {e}')
            return False
    logger.info('check online node={count}, total node={num}', count=count, num=len(dicts))
    if count == len(dicts):
        return True
    return False


def is_x86():
    """获取cpu架构是否是x86"""
    machine = platform.uname().machine
    return 'x86' in machine


def modify_tag_by_cpu_arch(tag: str):
    """根据cpu架构修改镜像版本"""
    if is_x86():
        if tag.endswith('amd64'):
            return tag
        else:
            return f'{tag}-amd64'
    else:
        if tag.endswith('arm64'):
            return tag
        else:
            return f'{tag}-arm64'


def modify_config_by_cpu_arch(config: str):
    """根据cpu架构修改配置中的镜像版本"""

    def trans(x: str):
        return modify_tag_by_cpu_arch(x) if x.strip().startswith('image: ') else x

    return '\n'.join(trans(i) for i in config.splitlines())


def add_new_publish(p: 'Publish'):
    """
    创建新的发布, 将发布配置写到 publish 目录, 作为待处理的发布排队
    """
    t = time13()
    file = os.path.join(publish_dir, f'{t}.json')
    while os.path.isfile(file):
        t = time13()
        file = os.path.join(publish_dir, f'{t}.json')
    with open(file, 'wt') as f:
        json.dump(p.dict(), f, sort_keys=True, indent=2)


def get_next_release() -> Optional['Publish']:
    """
    获取下一个待处理发布
    """
    ts = list(sorted(i[:-5] for i in os.listdir(publish_dir) if i.endswith('.json')))
    if not ts:
        return None
    for i in ts:
        filename = f'{i}.json'
        file = os.path.join(publish_dir, filename)
        try:
            with open(file, 'rt') as f:
                res = json.load(f)
                res['filename'] = filename
                res = Publish(**res)
            return res
        except Exception as e:
            output = os.popen(f'mv {file} {publish_fail_dir}').read()
            logger.info('get next release read fail, move to fail dir, e={}, output={}', e=e, output=output)


def run_job_now(job: Job):
    try:
        logger.info(f'run job: {job.name} now')
        job.pause()
        job.func(*job.args, **job.kwargs)
    finally:
        job.resume()


def retry_call(fun, args=(), kw=None, n: int = 1, delay: int = 0, on: list = None,
               default=None, fallback=None, random_delay: tuple = None,
               count: Value = None, stack_info: bool = True):
    """
    重试调用
    :param fun: 被重试函数
    :param args: 被重试函数参数
    :param kw: 被重试函数参数
    :param n: 重试多少次
    :param delay: 调用失败后延迟多长时间再调用下一次
    :param on: 对这些异常进行重试，默认是Exception
    :param default: 调用失败返回该默认值
    :param fallback: 调用失败且没有默认值，返回改回调方法的返回值, 会增加一个 exception 参数
    :param random_delay: 随机延迟，二元组表示最小最大值或函数返回随机值
    :param count: 用来获取重试了多少次
    :param stack_info: 是否打印异常栈信息
    """
    kw = dict() if kw is None else kw
    on = (Exception,) if on is None else on if isinstance(on, Iterable) else (on,)
    for c in range(n):
        try:
            return fun(*args, **kw)
        except Exception as e:
            if n - c == 1:
                if default is not None:
                    return default
                elif fallback is not None:
                    kw['exception'] = e
                    fallback(*args, **kw)
                    raise e
            else:
                if any(isinstance(e, i) for i in on):
                    if random_delay is None:
                        t = delay
                    elif callable(random_delay):
                        t = float(round(random_delay(), 3))
                    else:
                        t = float(round(random.random() * (random_delay[1] - random_delay[0]) + random_delay[0], 3))
                    logger.info(f'got {e} when call {fun}, already retry {c + 1}/{n}, sleep {t} and retry', exc_info=e,
                                stack_info=stack_info)
                    if t > 0:
                        time.sleep(t)
                else:
                    raise e
        finally:
            if count is not None:
                count.value = c + 1


def check_auto_drive_mode() -> bool:
    """检查是否是自动驾驶状态"""
    file = os.getenv('AUTOPILOT_STATE', '/autocar/autopilot_state/autopilot_state')
    if os.path.isfile(file):
        with open(file, 'rt') as f:
            state = f.read().strip()
        return state == '1'
    else:
        return False


def get_auto_stop_host() -> str:
    """系统架构组停服务API地址"""
    file = os.getenv('SYSTEM_HOST', '/autocar/autopilot_state/system_master_host')
    if os.path.isfile(file):
        with open(file, 'rt') as f:
            host = f.read().strip()
        return host
    else:
        return None


def get_uptime():
    """返回系统启动了多少秒"""
    if 'linux' in sys.platform:
        with open('/proc/uptime', 'r') as f:
            return float(f.readline().split()[0])
    else:
        return time.time() - int(
            re.match(r'.*\ssec\s=\s(\d+).*', os.popen('sysctl kern.boottime kern.boottime').readline()).groups()[0])


# === model ===


class App(BaseModel):
    """
    一个app对应 deploy-home 的 apps 目录下的一个文件夹

    apps
      | - app_name
      |     | - compose.yaml 软连接, 指向一个具体的 compose_{release_id}.yaml 表示当前启用的配置
      |     | - compose_{release_id}.yaml 每次发布的配置
      |     |

    """
    name: str
    current_release_id: Optional[str] = Field(None, description='当前的发布id')
    config: Optional[str] = Field(None, description='配置')
    update_time: int = Field(default_factory=time13)
    image: str = Field(None, description='当前镜像名')

    @property
    def home(self):
        return os.path.join(apps_dir, self.name)

    @property
    def config_path(self):
        """配置文件路径"""
        return os.path.join(self.home, f'compose_{self.get_or_gen_release_id()}.yaml')

    def get_or_gen_release_id(self):
        if not self.current_release_id:
            self.current_release_id = datetime.fromtimestamp(self.update_time / 1000).strftime('%Y%m%d_%H%M%S')
        return self.current_release_id

    @property
    def config_link_path(self):
        """配置文件链接路径"""
        return os.path.join(self.home, f'compose.yaml')

    @property
    def images(self) -> List[List[str]]:
        """app中所有涉及到的镜像"""
        res = [i.strip()[7:].strip().split(':') for i in self.config.splitlines() if i.strip().startswith('image: ')]
        return res

    def get_running_images(self) -> Iterator[Tuple[str]]:
        """获取运行中的容器"""
        output = os.popen(f'{docker_compose} -f {self.config_link_path} images').read().splitlines()
        if len(output) < 2:
            return []
        for i in output[2:]:
            _, image, tag, *_ = i.split()
            yield image, tag

    @property
    def new_images(self) -> Iterator[List[str]]:
        """app中本地不存在的新镜像"""
        images = get_local_images()
        return (i for i in self.images if (':'.join(i) if len(i) > 1 else i[0] + ':latest') not in images)

    @property
    def old_images(self) -> Iterator[List[str]]:
        """app中本地存在的镜像"""
        images = get_local_images()
        return (i for i in self.images if (':'.join(i) if len(i) > 1 else i[0] + ':latest') in images)

    @property
    def exists(self):
        """判断app是否存在, 要求存在app目录且目录不为空"""
        return os.path.isdir(self.home) and os.listdir(self.home)

    def switch_conf_link(self, remove=False):
        """切换软连接"""
        if remove:
            self.run_cmd(f'rm -f {self.config_link_path} && ln -s {self.config_path} {self.config_link_path}')
        else:
            self.run_cmd(f'ln -s {self.config_path} {self.config_link_path}')

    def create_home(self):
        """创建app目录"""
        os.makedirs(self.home, exist_ok=True)
        logger.info(f'create app home {self.home}')
        self.write_create_time(self.update_time)

    def create(self):
        """创建"""
        if self.exists:
            logger.error('app already exists')
            return False
        elif self.config is None:
            logger.error('app already exists')
            return False
        self.create_home()
        self.save_config()
        self.download_images()
        self.switch_conf_link(False)
        self.up()

    def update(self):
        """更新"""
        self.save_config()
        self.download_images()
        self.down()
        self.switch_conf_link(True)
        self.up()

    def apply(self):
        """应用"""
        if self.exists:
            self.update()
        else:
            self.create()

    def rollout(self, release: str) -> bool:
        """回滚到app的指定release"""
        if release in set(self.list_release()):
            self.current_release_id = release
            self.config = None
            self.down()
            self.switch_conf_link()
            self.up()
        else:
            logger.error(f'no such release {release}')
            return False

    def up(self, detach=True):
        """创建容器,启动app"""
        self.run_cmd(f'{docker_compose} -f {self.config_link_path} up {"-d" if detach else ""} --no-color ')

    def down(self):
        """停止app,删除容器"""
        self.run_cmd(f'{docker_compose} -f {self.config_link_path} down')

    def down_rmi(self):
        """停止app,删除容器"""
        self.run_cmd(f'{docker_compose} -f {self.config_link_path} down --rmi all')

    def download_images(self):
        """下载镜像"""
        for img in self.new_images:
            docker_pull(*img)

    def download_images_all(self, p: 'Publish'):
        """下载镜像"""
        for img in self.images:
            docker_pull_all(p, *img)

    def push_images(self, p: 'Publish'):
        """下载镜像"""
        for img in self.images:
            docker_push(p, *img)

    def save_config(self):
        """保存app配置到app目录中"""
        with open(self.config_path, 'wt') as f:
            f.write(f'# Field:time: {self.update_time} \n')
            f.write(f'# Field:time_str: {self.update_time_str} \n')
            f.write(f'# Field:release_id: {self.current_release_id} \n')
            f.write(self.config)

    def read_current_config(self):
        """读取当前配置"""
        with open(self.config_path, 'rt') as f:
            self.config = ''.join(i for i in f.readlines() if not i.startswith('# Field:'))
            return self.config

    def get_config_fields(self) -> Dict[str, str]:
        """读取当前配置的fields"""
        with open(self.config_path, 'rt') as f:
            fields = (i[8:].split(':', 1) for i in f.readlines() if i.startswith('# Field:'))
        return {i[0].strip(): i[1].strip() for i in fields if len(i) > 1}

    def read_create_time(self) -> int:
        """读取创建时间"""
        with open(os.path.join(self.home, 'create_time'), 'rt') as f:
            return int(f.read().strip())

    def write_create_time(self, v: int):
        """写入创建时间"""
        with open(os.path.join(self.home, 'create_time'), 'wt') as f:
            f.write(str(v))

    @property
    def update_time_str(self):
        return time_fmt(self.update_time)

    def run_cmd(self, cmd: str, print_err_to_stdout=True):
        """执行shell命令"""
        if print_err_to_stdout:
            cmd += ' 2>&1'
        output = os.popen(cmd).read().strip()
        logger.info(f'[release_id]: {self.current_release_id} [exe] {cmd} [output] {output}')
        return output

    @classmethod
    def load_app(cls: Type[T], name: str) -> Optional[T]:
        app = App(name=name)
        if not app.exists:
            logger.error(f'app {name} not exists')
            return None
        app.load_current_release()
        app.read_current_config()
        return app

    @classmethod
    def load_apps(cls: Type[T]) -> List[T]:
        res = (App.load_app(i) for i in os.listdir(apps_dir))
        return [i for i in res if i is not None]

    def list_release(self):
        """列出app的所有release"""
        return (i[8:-5] for i in os.listdir(self.home) if i.endswith('.yaml') and i.startswith('compose_'))

    def load_current_release(self):
        """载入当前的release"""
        link_path = self.config_link_path
        if not os.path.isfile(link_path):
            logger.error(f'app {self.name} has no current release, soft link {link_path} not exists')
            return
        file = os.path.basename(os.readlink(link_path))
        self.current_release_id = file.rsplit('.', 1)[0][8:]
        return self.current_release_id


class Config(BaseModel):
    host: str = '0.0.0.0'
    port: int = 3555
    startup_reporting_url: Optional[str] = Field(None, description='开机上报url')
    plate: str = ''
    brand: str = ''
    ip: str = ''
    mac: str = ''
    ipv4: str = ''
    msg_topic = 'report/message'
    dep_topic = 'report/deploy'
    pro_topic = 'report/progress'
    sub_topic = 'deploy/image'

    @classmethod
    def read_conf(cls: Type[T]) -> T:
        if not os.path.isfile(conf_file):
            return cls()
        with open(conf_file, 'rt', encoding='utf8') as f:
            return cls(**json.load(f))

    def save_conf(self):
        if os.path.isfile(vehicle_config):
            with open(vehicle_config, 'rt', encoding='utf8') as f:
                for line in f.readlines():
                    line = line.strip().replace('"', '')
                    a = line.split(':')
                    code = a[0].strip()
                    value = a[1].strip()
                    if code == 'plate':
                        self.plate = value
                    if code == 'brand':
                        self.brand = value
                    if code == 'ip':
                        self.ip = value
        self.ipv4 = get_host_ip()
        # self.mac = get_mac_address()
        self.mac = get_mac_ipv4(self.ipv4)
        with open(conf_file, 'wt', encoding='utf8') as f:
            return json.dump(self.dict(exclude={'config'}), f, sort_keys=True, indent=2)


class PublishStatus(IntEnum):
    INIT = 0
    CHECK_MASTER = 10
    STOP_SERVICE = 20
    IMAGE_DOWNLOADED = 30
    IMAGE_PUSHED = 40
    UPGRADED = 50
    INTERRUPTED = 60
    FAIL = -10


class PublishStatusCode(IntFlag):
    """发布状态"""
    WAIT_MASTER = 10  # 等待部署
    STOP_START = 20  # 停服务中
    STOP_SUCCESS = 21  # 停服务成功
    STOP_FAILED = 22  # 停服务失败
    PULL_START = 30  # 下载中
    PULL_SUCCESS = 31  # 下载成功
    PULL_FAIL = 32  # 下载失败
    PUSH_START = 40  # 上传中
    PUSH_SUCCESS = 41  # 上传成功
    PUSH_FAIL = 42  # 上传失败
    UPGRADE_START = 50  # 升级中
    UPGRADE_SUCCESS = 51  # 升级成功
    UPGRADE_FAILED = 52  # 升级失败
    UPGRADE_INTERRUPT = 60  # 用户中断


class PublishAppConfig(BaseModel):
    """一次发布的app内容"""
    image: str = Field(description='应用镜像')
    app_name: str = Field(description='应用名称')
    config: str = Field(description='配置')
    pre_check: List[str] = Field(default=[], description='升级前检查')


class PublishDetailResp(BaseModel):
    """一次发布的详情"""
    release_id: str = Field(alias='publishTrace', description='发布id')
    padSn: str = Field(alias='padSn', description='padSn')
    images: Optional[List[str]] = Field(None, description='镜像列表')
    token: Optional[str] = Field(None, description='token')
    callbackUrl: Optional[str] = Field(None, description='回调地址')
    apps: List[PublishAppConfig] = Field(None, description='发布的应用详细配置')
    timeRange: Optional[Tuple[int, int]] = Field(default=None, description='限制升级时间段')
    upgradeOnBoot: Optional[bool] = Field(default=None, description='在启动的时候升级')
    reportingUrl: Optional[str] = Field(None, description='开机上报地址')
    isMaster: Optional[bool] = Field(default=None, description="是否是master节点，0：slave节点 1：master节点")
    status_url: Optional[str] = Field(None, description='获取master状态url')
    interrupt_url: Optional[str] = Field(None, description='获取中断状态url')
    upgradeMode: int = Field(default=0, description="版本升级方式，0：立即升级 1，定时升级；2：启动升级 3：提示升级")


class PublishResp(BaseModel):
    token: str = Field(None, description='token')
    config_url: str = Field(None, description='上报url')
    device_no: str = Field(None, description='设备id')
    release_id: str = Field(None, description='发布id')


class PublishResponse(BaseModel):
    """一次发布的详情"""
    deviceNo: str = Field(None, description='设备id')
    taskId: str = Field(None, description='发布id')
    taskItemId: str = Field(None, description='发布详情id')
    images: Optional[List[str]] = Field(None, description='镜像列表')
    apps: List[PublishAppConfig] = Field(None, description='发布的应用详细配置')
    isMaster: Optional[bool] = Field(default=None, description="是否是master节点，0：slave节点 1：master节点")
    statusUrl: Optional[str] = Field(None, description='获取服务端状态')
    deviceType: int = Field(1, description='设备类型:1车，2路')


class Publish(BaseModel):
    device_no: str = Field(description='设备id')
    release_id: str = Field(description='发布id')
    task_item_id: str = Field(None, description='发布详情id')
    status: PublishStatus = Field(default=PublishStatus.INIT, description='状态')
    log: List[str] = Field(default_factory=list, description='日志')
    filename: Optional[str] = Field(None, description='文件名')
    images: Optional[List[str]] = Field(None, description='镜像列表')
    apps: Optional[List[PublishAppConfig]] = Field(None, description='发布的应用详细配置')
    download_image_max_retry: int = Field(2, description='下载镜像最大重试次数')
    push_image_max_retry: int = Field(2, description='上传镜像最大重试次数')
    stop_service_max_retry: int = Field(6, description='停止服务最大重试次数')
    upgrade_max_retry: int = Field(1, description='执行升级最大重试次数')
    master_max_retry: int = Field(60, description='获取master状态最大重试次数')
    time_range: Optional[Tuple[int, int]] = Field(default=None, description='限制升级时间段')
    upgrade_on_boot: Optional[bool] = Field(default=None, description='在启动的时候升级')
    retry_count: int = Field(0, description='当前重试次数计数器')
    upgrade_mode: int = Field(0, description='升级方式,0：立即升级 1，定时升级；2：启动升级 3：提示升级')
    is_master: Optional[bool] = Field(default=None, description='是否是master节点')
    status_url: Optional[str] = Field(None, description='获取任务状态url')
    device_type: int = Field(1, description='设备类型:1车，2路')
    last_image: str = Field(None, description='历史版本')

    def write(self):
        file = os.path.join(publish_dir, self.filename)
        with open(file, 'wt') as f:
            json.dump(self.dict(exclude={'filename'}), f, sort_keys=True, indent=2)

    def _write_and_move(self, d):
        file = os.path.join(publish_dir, self.filename)
        with open(file, 'wt') as f:
            json.dump(self.dict(exclude={'filename'}), f, sort_keys=True, indent=2)
        cmd = f'mv {file} {d} 2>&1'
        output = os.popen(cmd).read()
        logger.info(f'exe: {cmd} output: {output}')

    def iter_apps(self):
        if not self.apps:
            return
        for i in self.apps:
            yield App(name=i.app_name, config=i.config, current_release_id=self.release_id, image=i.image)

    def move_to_fail(self):
        self._write_and_move(publish_fail_dir)

    def move_to_success(self):
        self._write_and_move(publish_success_dir)

    def move_to_interrupt(self):
        self._write_and_move(publish_interrupt_dir)

    def move_to_cancel(self):
        self._write_and_move(publish_interrupt_dir)

    def report_status_async(self, s: int, msg='', seq=None):
        pool.submit(self.report_status, s, msg, seq)

    def report_status(self, s: int, msg='', seq=None):
        """向服务端报告状态"""
        try:
            data = {'images': self.images, 'taskId': self.release_id, 'taskItemId': self.task_item_id,
                    'deviceNo': self.device_no, 'ip': conf.ip, 'time': time13(), 'stepResult': s, 'stepMessage': msg,
                    'lastVersion': self.last_image}
            # res = retry_call(http.post, args=(self.callback_url,), kw={'json': params, 'timeout': (10, 10)},
            #                  n=2, delay=2).text
            processor.process_pub(f'{conf.dep_topic}/{conf.mac}', data)
            logger.info('report deploy status: {data}', data=json.dumps(data))
            # logger.info(f'{self.release_id} report status s:[{s}] msg:{msg} seq:{seq}')
        except Exception as e:
            logger.info(f'{self.release_id} report deploy status fail s:[{s}] msg:{msg} seq:{seq}, e:{e}')

    def check_retry_and_time_range(self, count: int, err_msg: str):
        """检查重试次数,超过重试次数返回False"""
        if self.time_range and time13() > self.time_range[-1]:
            self.report_status_async(PublishStatusCode.UPGRADE_FAILED, msg='beyond time range')
            self.status = PublishStatus.FAIL
            self.write()
            self.move_to_fail()
            logger.info(f'release_id: {self.release_id} move to fail, err:beyond time range')
            return False
        if self.retry_count >= count:
            self.report_status_async(PublishStatusCode.UPGRADE_FAILED, msg=err_msg)
            self.status = PublishStatus.FAIL
            self.write()
            self.move_to_fail()
            logger.info(f'release_id: {self.release_id} move to fail, err:{err_msg}, count:{count}')
            return False
        return True

    @logger.catch
    def auto_stop_server(self) -> Optional[bool]:
        """停止MAP服务"""
        if self.is_master is False:
            self.status = PublishStatus.STOP_SERVICE
            return True
        image = None
        for i, app in enumerate(self.iter_apps()):
            if app.name == 'autocar':
                image = app.image
        if image is None:
            self.status = PublishStatus.STOP_SERVICE
            return True
        url = get_auto_stop_host()
        logger.info(f'release_id {self.release_id} start stop system map server,url: {url}')
        if url is None:
            self.status = PublishStatus.STOP_SERVICE
            return True
        params = {'images': image, 'token': self.release_id, 'time': time13(), 'src': 'upgrade_agent'}
        try:
            resp = retry_call(http.post, args=(f'http://{url}/api/auto_stop',),
                              kw={'json': params, 'timeout': (10, 10)}, n=1, delay=2)
            logger.debug(f'get url result: {resp}')
            if resp is None or resp.json().get('code') == 1:
                logger.info(f'release_id {self.release_id} stop system server success')
                self.log.append(f'{time_fmt(time13())}: stop system server success')
                self.status = PublishStatus.STOP_SERVICE
                self.retry_count = 0
                return True
            else:
                self.retry_count += 1
                res = resp.json().get('data')
                if '[1:auto-pilot]' in res:
                    msg = '车俩处于自动驾驶状态，请等待'
                elif '[6:remote-pilot]' in res:
                    msg = '车俩处于远程平行驾驶状态，请等待'
                else:
                    msg = res
                self.report_status_async(PublishStatusCode.WAIT_MASTER, msg=msg)
                return False
        except Exception as e:
            logger.info(f'release_id: {self.release_id} stop system server fail, e:{e}')
            self.retry_count += 1
            self.report_status_async(PublishStatusCode.WAIT_MASTER, msg=f'停止MAP服务失败，原因：{str(e)}')
        finally:
            self.write()
            self.check_retry_and_time_range(self.stop_service_max_retry, '停止MAP服务失败，原因：超过最大重试次数')

    @logger.catch
    def download_image(self) -> Optional[bool]:
        """下载镜像"""
        logger.info(f'release_id {self.release_id} start download image')
        if self.retry_count == 0:
            self.report_status_async(PublishStatusCode.PULL_START)
        try:
            for i, app in enumerate(self.iter_apps()):
                if not app.exists:
                    app.create_home()
                app.save_config()
                app.download_images_all(self)
            logger.info(f'release_id: {self.release_id} download images success')
            self.log.append(f'{time_fmt(time13())}: image downloaded')
            self.status = PublishStatus.IMAGE_DOWNLOADED
            self.retry_count = 0
            self.report_status_async(PublishStatusCode.PULL_SUCCESS)
            return True
        except Exception as e:
            logger.info(f'release_id: {self.release_id} downloaded images fail, e:{e}')
            self.retry_count += 1
            self.report_status_async(PublishStatusCode.PULL_FAIL, msg=f'镜像下载失败，原因：{str(e)}')
        finally:
            self.write()
            self.check_retry_and_time_range(self.download_image_max_retry, '镜像下载失败，原因：超过最大重试次数')

    @logger.catch
    def push_image(self) -> Optional[bool]:
        """上传镜像"""
        if self.is_master is False:
            self.status = PublishStatus.IMAGE_PUSHED
            return True
        logger.info(f'release_id {self.release_id} start push image')
        if self.retry_count == 0:
            self.report_status_async(PublishStatusCode.PUSH_START)
        try:
            for i, app in enumerate(self.iter_apps()):
                app.push_images(self)
            logger.info(f'release_id: {self.release_id} image push success')
            self.log.append(f'{time_fmt(time13())}: image push success')
            self.status = PublishStatus.IMAGE_PUSHED
            self.retry_count = 0
            self.report_status_async(PublishStatusCode.PUSH_SUCCESS)
            return True
        except Exception as e:
            logger.info(f'release_id: {self.release_id} image push fail, e:{e}')
            self.retry_count += 1
            self.report_status_async(PublishStatusCode.PUSH_FAIL, msg=f'镜像上传本地仓库失败，原因：{str(e)}')
        finally:
            self.write()
            self.check_retry_and_time_range(self.push_image_max_retry, '镜像上传本地仓库失败，原因：超过最大重试次数')

    @logger.catch
    def upgrade(self) -> Optional[bool]:
        """升级"""
        logger.info(f'release_id {self.release_id} start do upgrade')
        if self.retry_count == 0:
            self.report_status_async(PublishStatusCode.UPGRADE_START)
        try:
            count = 0
            real_count = 0
            for app in self.iter_apps():
                if app.name == APP_NAME:
                    self.status = PublishStatus.UPGRADED
                    self.report_status_async(PublishStatusCode.UPGRADE_SUCCESS)
                    self.write()
                    self.move_to_success()
                    app.run_cmd(f'docker run --rm -i '
                                f'-v /opt/sunflower:/opt/sunflower '
                                f'-v /var/run/docker.sock:/var/run/docker.sock '
                                f'{modify_tag_by_cpu_arch(self.images[0])} upgrade-self '
                                # f'mogohub.tencentcloudcr.com/public/deploy-agent:$VERSION upgrade-self '
                                f'--release={app.current_release_id} '
                                # f'--config={b64encode(app.config).decode()}'
                                )
                else:
                    for i in app.get_running_images():
                        # images[i[0]] = i[1] if len(i) > 1 else 'latest'
                        logger.info(f'release_id {self.release_id} last img:{i[0]}:{i[1]}')
                        self.last_image = f'{i[0]}:{i[1]}'
                        self.report_status_async(PublishStatusCode.UPGRADE_START)
                    app.down()
                    app.switch_conf_link(True)
                    app.up()
                count += 1
                img = f'{app.images[0][0]}:{app.images[0][1]}'
                cmd = f'docker inspect --format ''{{.State.Running}}'' ' \
                      f'$(docker ps -q --filter ancestor={img})'
                output = os.popen(cmd).read().strip()
                logger.info(f'release_id {self.release_id} cmd:{cmd} ,output:{output}')
                if output == 'true':
                    real_count += 1
                else:
                    logger.info(f'release_id {self.release_id} upgrade failed:{output}')
            logger.info(f'release_id {self.release_id} count:{count} ,real_count:{real_count}')
            if count == real_count:
                logger.info(f'release_id {self.release_id} upgrade success')
                self.status = PublishStatus.UPGRADED
                self.log.append(f'{time_fmt(time13())}: upgrade success')
                self.retry_count = 0
                self.report_status_async(PublishStatusCode.UPGRADE_SUCCESS)
                return True
            else:
                self.retry_count += 1
                self.report_status_async(PublishStatusCode.UPGRADE_FAILED, msg=f'升级失败，原因：无法启动容器，请联系运维人员')
        except Exception as e:
            logger.info(f'release_id: {self.release_id} upgrade fail: e:{e}')
            self.retry_count += 1
            self.report_status_async(PublishStatusCode.UPGRADE_FAILED, msg=f'升级失败，原因：{str(e)}')
        finally:
            self.write()
            self.check_retry_and_time_range(self.upgrade_max_retry, '升级失败，原因：超过最大重试次数')

    def check_master_status(self) -> Optional[bool]:
        """如果是master节点,返回true;如果是slave节点且master启动成功,返回true"""
        if self.is_master:
            self.status = PublishStatus.CHECK_MASTER
            return True
        if not self.check_retry_and_time_range(self.master_max_retry, '等待终止，原因：master节点超过60分钟未完成升级'):
            return
        # params = urllib.parse.urlencode(
        #     {'publishTrace': self.release_id, 'token': self.token, 'deviceNo': self.device_no})
        # url = f'{self.status_url}?{params}'
        # logger.debug(f'get url {url}')
        try:
            # res = retry_call(http.get, args=(url,), kw={'timeout': (10, 10)}, n=1, delay=1).json()
            master_status = call_status_server(self.release_id, self.task_item_id, self.device_no, self.status_url)[1]
            if master_status == PublishStatusCode.UPGRADE_SUCCESS:
                logger.info(f'release_id: {self.release_id} check master status success')
                self.retry_count = 0
                self.status = PublishStatus.CHECK_MASTER
                self.log.append(f'{time_fmt(time13())}: check master status success')
                return True
            elif master_status == PublishStatusCode.UPGRADE_FAILED:
                logger.info(f'release_id: {self.release_id} check master upgrade failed')
                self.status = PublishStatus.FAIL
                self.report_status_async(PublishStatusCode.UPGRADE_FAILED)
            else:
                logger.info(f'release_id: {self.release_id} check master status wait 60s, res: {master_status}')
                self.report_status_async(PublishStatusCode.WAIT_MASTER)
                self.retry_count += 1
                time.sleep(60)
        except Exception as e:
            logger.warning(f'release_id {self.release_id} check master status fail, e: {e}')
            self.retry_count += 1
            self.report_status_async(PublishStatusCode.WAIT_MASTER, msg=f'获取master状态失败，原因：{str(e)}')
        finally:
            self.write()
            return True

    def check_interrupt_status(self) -> Optional[bool]:
        """获取中断状态"""
        # params = urllib.parse.urlencode({'publishTrace': self.release_id, 'token': self.token})
        # url = f'{self.interrupt_url}?{params}'
        try:
            # res = retry_call(http.get, args=(url,), kw={'timeout': (10, 10)}, n=1, delay=1).json()
            master_status = call_status_server(self.release_id, self.task_item_id, self.device_no, self.status_url)[1]
            if master_status == PublishStatusCode.UPGRADE_INTERRUPT:
                logger.info(f'release_id {self.release_id} get interrupt status success')
                self.log.append(f'{time_fmt(time13())}: get interrupt status success')
                self.status = PublishStatus.INTERRUPTED
                self.report_status_async(PublishStatusCode.UPGRADE_INTERRUPT)
        except Exception as e:
            logger.warning(f'release_id {self.release_id} get interrupt status fail, e: {e}')
        finally:
            self.write()
            return True


# === fast api ===

api = FastAPI()
conf: Config = None


@api.on_event('startup')
def startup():
    os.makedirs(apps_dir, exist_ok=True)
    os.makedirs(publish_dir, exist_ok=True)
    os.makedirs(publish_fail_dir, exist_ok=True)
    os.makedirs(publish_success_dir, exist_ok=True)
    os.makedirs(publish_interrupt_dir, exist_ok=True)
    # if is_ros_master():
    load_hosts()
    global conf
    conf = Config.read_conf()
    if not conf.plate:
        plate = 'node'
    else:
        plate = conf.plate
    processor.establish_conn(f'{conf.mac}_{conf.ip}_{plate}')
    # processor.process_sub(f'{conf.sub_topic}/{conf.mac}/#')
    sche.val.start()
    logger.info('scheduler start')
    # handle_publish_job.val = sche.val.add_job(handle_publish, trigger=CronTrigger(minute='*/5'), coalesce=True,
    #                                           max_instances=1)
    handle_publish_job.val = sche.val.add_job(handle_publish, 'interval', minutes=5, coalesce=True, max_instances=1)
    logger.info(f'add job handle_publish, next run: {handle_publish_job.val.next_run_time}')
    pool.submit(lambda: run_job_now(handle_publish_job.val))


def call_status_server(taskId: str, taskItemId: str, deviceNo: str, statusUrl: str):
    try:
        params = {'taskId': taskId, 'taskItemId': taskItemId, 'deviceNo': deviceNo}
        res = retry_call(http.post, args=(statusUrl,),
                         kw={'json': params, 'timeout': (10, 10)}, n=1, delay=1)
        logger.info(f'call status server, params: {json.dumps(params)}, response: {res}')
        if res is None:
            return None, None
        res_j = res.json()
        if res_j.get('code') == 200:
            data = res_j.get('data')
            logger.info(f'call status server, result: {data}')
            if data is None or data == '':
                return None, None
            data_d = json.dumps(data)
            data_j = json.loads(data_d)
            task_status = data_j.get('task_status')
            master_status = data_j.get('master_status')
            return task_status, master_status
        else:
            return None, None
    except Exception as e:
        logger.error(f'call status server fail, e: {e}')
        return None, None


def send_to_slave(pub: dict):
    try:
        task_status, master_status = call_status_server(pub.get('taskId'), pub.get('taskItemId'),
                                                        pub.get('deviceNo'), pub.get('statusUrl'))
        if task_status is None or master_status is None or task_status == 60 or master_status > 0:
            return
        resp = PublishResponse(**pub)
        # loop = asyncio.get_event_loop()
        # result = loop.run_until_complete(xxx())
        asyncio.run(mqtt_publish(resp))
        # if pub.get('deviceType') == 2:
        #     return
        local_dict = np.load('file.npy', allow_pickle='TRUE').item()
        dicts = list(local_dict.items())
        logger.info('send to slave get ros dicts={dicts}', dicts=dicts)
        count = 0
        for i, j in dicts:
            if j == get_host_ip():
                continue
            url = f'http://{i}:3555/publishMqtt'
            pub['isMaster'] = False
            resp_slave = retry_call(http.post, args=(url,), kw={'json': pub, 'timeout': (10, 10)},
                                    n=10, delay=2)
            if resp_slave is None:
                return
            res_slave = resp_slave.json()
            if res_slave.get('code') == 0:
                count += 1
    except Exception as e:
        logger.warning(f'send to slave fail, e: {e}')
        return


@api.on_event('shutdown')
def shutdown():
    logger.info('shutdown ...')
    sche.val.shutdown()
    logger.info('scheduler shutdown')
    pool.shutdown()


@api.get('/publish')
def publish(token: str, config_url: str, device_no: str,
            release_id: str = Query(..., alias='publish_trace')):
    # skip mac check
    mac = get_mac_address()
    # if device_no != mac:
    #     log.info(f'new publish device_no not correct, mac:{mac} release_id:{release_id} device_no:{device_no}')
    p = Publish(token=token, config_url=config_url, device_no=mac, release_id=release_id)
    add_new_publish(p)
    if not is_handle_publish_job_running.val:
        pool.submit(lambda: run_job_now(handle_publish_job.val))
    return {'code': 0, 'msg': 'ok'}


@api.post('/publishMqtt')
async def mqtt_publish(resp: PublishResponse):
    mac = get_mac_address()
    p = Publish(device_no=mac, release_id=resp.taskId, task_item_id=resp.taskItemId, apps=resp.apps,
                images=resp.images, is_master=resp.isMaster, status_url=resp.statusUrl, device_type=resp.deviceType)
    add_new_publish(p)
    if not is_handle_publish_job_running.val:
        pool.submit(lambda: run_job_now(handle_publish_job.val))
    return {'code': 0, 'msg': 'ok'}


@api.get('/ping')
def ping():
    mac = get_mac()
    return {'code': 0, 'msg': 'ok', 'mac': mac}


@api.get('/report')
def report(mac: str):
    local_dict = np.load('file.npy', allow_pickle='TRUE').item()
    local_dict.setdefault('rosslave', mac)
    np.save('file.npy', local_dict)
    return {'code': 0, 'msg': 'ok', 'data': mac}


def handle_publish():
    """
    执行一次发布调度, 获取当前可执行的发布, 并执行它
    """
    is_handle_publish_job_running.val = True
    logger.info('handle publish')
    try:
        report_apps_info()
        pub = get_next_release()
        if pub is not None:
            logger.info(f'do handle publish: {pub.dict(exclude={"log"})}')
            do_handle_publish(pub)
        # elif is_master and check_online():
        #     fetch_task_pool()
        else:
            processor.process_sub(f'{conf.sub_topic}/{conf.mac}/#')
    finally:
        is_handle_publish_job_running.val = False


def do_handle_publish(p: Publish) -> Optional[bool]:
    if p.status == PublishStatus.CHECK_MASTER \
            or p.status == PublishStatus.IMAGE_DOWNLOADED\
            or p.status == PublishStatus.IMAGE_PUSHED:
        p.check_interrupt_status()
    if p.status == PublishStatus.INIT:
        if p.check_master_status():
            do_handle_publish(p)
    elif p.status == PublishStatus.CHECK_MASTER:
        if p.auto_stop_server():
            do_handle_publish(p)
    elif p.status == PublishStatus.STOP_SERVICE:
        if p.download_image():
            do_handle_publish(p)
    elif p.status == PublishStatus.IMAGE_DOWNLOADED:
        if p.push_image():
            do_handle_publish(p)
    elif p.status == PublishStatus.IMAGE_PUSHED:
        if p.upgrade():
            do_handle_publish(p)
    elif p.status == PublishStatus.UPGRADED:
        p.move_to_success()
        return
    elif p.status == PublishStatus.INTERRUPTED:
        p.move_to_interrupt()
        return
    else:
        p.log.append(f'{time_fmt(time13())}: unknown status {p.status}')
        p.move_to_fail()
        logger.warning('got a publish with unknown status, pub={p}', p=p.dict(exclude={'log'}))
        return


# === typer ===

typer_app = typer.Typer()
typer_app.command()(handle_publish)


@typer_app.command()
def report_apps_info():
    """上报应用信息"""
    try:
        # apps = App.load_apps()
        images = {}
        # for a in apps:
        #     for i in a.get_running_images():
        #         images[i[0]] = i[1] if len(i) > 1 else 'latest'
        cpu = get_cpu_info()
        mem = get_memory_info()
        disk = get_disk_info()
        # now_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
        params = {'car_num': conf.plate, 'brand': conf.brand, 'ip': conf.ip, 'deviceNo': conf.mac,
                  'images': images, 'time': time13(), 'cpu': cpu, 'mem': mem, 'disk': disk}

        logger.debug('report data: {param}', param=json.dumps(params))
        processor.process_pub(f'{conf.msg_topic}/{conf.mac}', params)
    except Exception as e:
        logger.info('report data fail, e={e}', e=e)


@typer_app.command()
def run(host: str = typer.Argument('0.0.0.0', help='监听ip,默认127.0.0.1'),
        port: int = typer.Argument(None, help='监听端口,3555')):
    """启动客户端服务"""
    conf = Config.read_conf()
    host = conf.host if host is None else host
    port = conf.port if port is None else port
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    uvicorn.run(f'{os.path.basename(__file__)[:-3]}:api', host=host, port=port)


@typer_app.command()
def apply(name: str = typer.Argument(..., help='app name'),
          file: str = typer.Option(..., '-f', '--file', exists=True, file_okay=True, readable=True, help='app config')):
    """应用本地配置文件更新应用"""
    with open(file, 'rt') as f:
        app = App(name=name, config=f.read())
        app.apply()


@typer_app.command()
def show_fields(name: str = typer.Argument(..., help='app name'),
                release_id: str = typer.Argument(None, help='指定发布版本')):
    """打印config fields"""
    app = App.load_app(name)
    if app is None:
        typer.echo(f'not such app: {name}', err=True)
        return
    for k, v in app.get_config_fields().items():
        typer.echo(f'{k}: {v}')


@typer_app.command()
def reset_all(confirm_reset: bool = typer.Option(..., '-y', '--yes', is_flag=True, prompt=True, help='确认删除')):
    """重置所有deploy配置和数据,通常来说这意味着删除 ~/.deploy """
    if confirm_reset:
        os.popen(f'rm -rf {sunflower_home}')
        typer.echo('done')
    else:
        typer.echo('user canceled')


@typer_app.command()
def list_release(name: str = typer.Argument(..., help='app name')):
    """输出指定app的所有release"""
    app = App.load_app(name)
    if app is None:
        typer.echo(f'not such app: {name}', err=True)
        return
    for i in app.list_release():
        typer.echo(i)


@typer_app.command()
def rollout(name: str = typer.Argument(..., help='app name'),
            release: str = typer.Argument(..., help='release id')):
    """回滚到指定release"""
    app = App.load_app(name)
    if app is None:
        typer.echo(f'no such app: {name}', err=True)
        return
    app.rollout(release)


@typer_app.command()
def status(name: str = typer.Argument(..., help='app name')):
    """显示app状态"""
    app = App.load_app(name)
    if app is None:
        typer.echo(f'no such app: {name}', err=True)
        return
    typer.echo(f'App {name}:')
    typer.echo(f'Current release: {app.current_release_id}')
    typer.echo('Images:')
    for i in app.images:
        typer.echo('  - ' + ':'.join(i))
    typer.echo()
    typer.echo('Ps:')
    output = os.popen(f'{docker_compose} -f {app.config_link_path} ps').read()
    typer.echo(output)


@typer_app.command()
def ls():
    """列出所有app"""
    typer.echo(f'{"App name":<20} Release')
    for i in os.listdir(apps_dir):
        app = App.load_app(i)
        typer.echo(f'{i:<20} {app.current_release_id}')


@typer_app.command()
def version():
    """打印版本"""
    typer.echo(VERSION)


@typer_app.command()
def show_mac():
    """显示设备id(eth00的mac地址)"""
    typer.echo(get_mac())


@typer_app.command()
def create_self_app(
        image: str = typer.Option('mogohub.tencentcloudcr.com/public/deploy-agent', '--image', help='image'),
        tag: str = typer.Option(VERSION, '--tag', help='image tag')):
    """创建 deploy-agent app 以便自己管理自己"""
    config = f'''
version: "3.9"
services:
  default:
    image: {image}:{tag}
    stdin_open: true
    volumes:
      - "/opt/sunflower:/opt/sunflower"
      - "/data/autocar:/autocar"
      - "/data/deploy-agent:/deploy-agent"
      - "/var/run/docker.sock:/var/run/docker.sock"
      - "/usr/bin/docker:/usr/bin/docker"
    network_mode: host
    restart: always
    privileged: true
    runtime: nvidia
    command:
      - "run"
    environment:
      SUNFLOWER_HOME: '/opt/sunflower'
      AUTOPILOT_STATE: '/autocar/autopilot_state/autopilot_state'
      SYSTEM_HOST: '/autocar/autopilot_state/system_master_host'
      VEHICLE_MONITOR: '/autocar/vehicle_monitor'
'''
    app = App(name=APP_NAME, current_release_id=VERSION, config=config)
    app.config = modify_config_by_cpu_arch(app.config)
    if not app.exists:
        app.create()
    else:
        typer.echo('already exists, skip')


@typer_app.command()
def upgrade_self(
        image: str = typer.Option('mogohub.tencentcloudcr.com/public/deploy-agent', '--image', help='image'),
        tag: str = typer.Option(VERSION, '--tag', help='image tag'),
        config: str = typer.Option(None, '--config', help='yaml config in base64'),
        release: str = typer.Option(VERSION, '--release', help='release version')):
    if not config:
        config = f'''
version: "3.9"
services:
  default:
    image: mogohub.tencentcloudcr.com/public/deploy-agent:v1.0.0_release-arm64
    stdin_open: true
    volumes:
      - "/opt/sunflower:/opt/sunflower"
      - "/data/autocar:/autocar"
      - "/data/deploy-agent:/deploy-agent"
      - "/var/run/docker.sock:/var/run/docker.sock"
      - "/usr/bin/docker:/usr/bin/docker"
    network_mode: host
    restart: always
    privileged: true
    runtime: nvidia
    command:
      - "run"
    environment:
      SUNFLOWER_HOME: '/opt/sunflower'
      AUTOPILOT_STATE: '/autocar/autopilot_state/autopilot_state'
      SYSTEM_HOST: '/autocar/autopilot_state/system_master_host'
      VEHICLE_MONITOR: '/autocar/vehicle_monitor'
'''
    else:
        config = b64decode(config).decode()
    app = App(name=APP_NAME, current_release_id=release, config=config, image=image)
    app.config = modify_config_by_cpu_arch(app.config)
    app.apply()


class SendTaskProcessor(object):

    def __init__(self, host, port, username, password):
        self.client = None
        self.host = host
        self.port = port
        self.username = username
        self.password = password

    def establish_conn(self, client_id):
        """建立连接"""

        self.client = Client(client_id=client_id)

        def on_connect(client, userdata, flags, rc):
            if rc == 0:
                logger.info('Connected to MQTT Broker!')

            else:
                logger.error("Failed to connect, return code {}".format(rc))
        try:
            params = {'ip': conf.ip, 'deviceNo': conf.mac, 'time': time13()}
            self.client.will_set("report/last/will", json.dumps(params), 1, False)
            self.client.on_connect = on_connect
            self.client.username_pw_set(self.username, self.password)
            self.client.clean_session = True
            self.client.reconnect_delay_set(min_delay=1, max_delay=120)
            self.client.connect(self.host, self.port, KEEP_LIVE)
            # self.client.loop_start()
        except Exception as ex:
            logger.error(f'mqt connect exception,msg:{ex}')

    def pub_message(self, topic, payload, qos=1, retain=True):
        """发布消息"""
        try:
            self.client.publish(topic, payload, qos, retain)
        except Exception as ex:
            logger.error(f'mqt pub message exception,msg:{ex}')

    def sub_message(self, topic):
        """订阅消息"""
        def on_message(client, userdata, msg):
            try:
                """处理接收到的消息"""
                now_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
                # 注意这里的msg是一个json字符串格式
                recv_msg = json.loads(msg.payload)
                logger.info(f'receive message,topic:{topic}')
                if check_online():
                    send_to_slave(recv_msg)
            except Exception as e:
                logger.error(f'mqt on message error,msg:{e}')
        try:
            self.client.subscribe(topic)
        except Exception as ex:
            logger.error(f'mqt sub message error,msg:{ex}')
        else:
            # 处理接收到的消息
            self.client.on_message = on_message

    def process_sub(self, topic):
        # 订阅topic
        self.client.loop_start()
        self.sub_message(topic)
        # self.client.loop_forever()

    def process_pub(self, topic, msg):
        # 发布topic
        self.client.loop_start()
        data = json.dumps(msg)
        self.pub_message(topic, data)


# ===常量===
docker_compose = find_docker_compose_cmd()
sunflower_home = os.getenv('SUNFLOWER_HOME') or os.path.join(os.getenv('HOME'), '.deploy')
conf_dir = os.path.join(sunflower_home, 'mqtt')
conf_file = os.path.join(conf_dir, 'config.json')
apps_dir = os.path.join(sunflower_home, 'apps')
publish_dir = os.path.join(sunflower_home, 'publish/mqtt')
publish_fail_dir = os.path.join(sunflower_home, 'publish/failed')
publish_success_dir = os.path.join(sunflower_home, 'publish/done')
publish_interrupt_dir = os.path.join(sunflower_home, 'publish/interrupt')
vehicle_monitor = os.getenv('VEHICLE_MONITOR')
vehicle_config = os.path.join(vehicle_monitor, 'vehicle_config.txt')

http = requests.session()
http.keep_alive = False  # 关闭多余连接

pool = ThreadPoolExecutor(10)
docker = Value(APIClient)
sche = Value(lambda: BackgroundScheduler(
    executors={'default': ApsThreadPoolExecutor()},
    job_defaults={'coalesce': False, 'max_instances': 1}
))
# 定时处理发布
handle_publish_job: Value[Job] = Value()
is_handle_publish_job_running: Value[bool] = Value()

# HOST = "172.30.3.147"
# HOST = "emqx-bj.zhidaozhixing.com"
HOST = "152.136.10.223"
PORT = 1883
USERNAME = "titan"
# PASSWORD = "mogo@zhidao10"
PASSWORD = "mogo#zhidao10"
KEEP_LIVE = 30
processor = SendTaskProcessor(HOST, PORT, USERNAME, PASSWORD)

if __name__ == '__main__':
    if not os.path.isfile(conf_file):
        os.makedirs(conf_dir, exist_ok=True)
    Config().save_conf()
    typer_app()
