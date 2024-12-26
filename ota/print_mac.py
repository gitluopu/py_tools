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


def get_mac() -> Optional[str]:
    """获取设备mac地址"""
    try:
        if 'linux' in sys.platform:
            ifs = set(netifaces.interfaces())
            print(ifs)
            if 'eth0' in ifs:
                return netifaces.ifaddresses('eth0')[netifaces.AF_LINK][0]['addr']
            else:
                return netifaces.ifaddresses('enp2s0')[netifaces.AF_LINK][0]['addr']
        else:
            return netifaces.ifaddresses('en0')[netifaces.AF_LINK][0]['addr']
    except Exception as e:
        print('get device mac fail e={e}', e=e)
        return None

get_mac()