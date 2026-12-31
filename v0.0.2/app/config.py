# -*-  coding : utf-8 -*-
# @Time : 2024/8/7 下午6:06
# @Autor : LceAn
# @File : config.py
# @Software : PyCharm


import math
import os


DOCKER_API_URL = os.getenv("DOCKER_API_URL", "http://127.0.0.1:2375").rstrip("/")
DOCKER_API_TIMEOUT = float(os.getenv("DOCKER_API_TIMEOUT", "5"))

DOCKER_STATS_WORKERS = int(os.getenv("DOCKER_STATS_WORKERS", "4"))
if not math.isfinite(DOCKER_API_TIMEOUT) or DOCKER_API_TIMEOUT <= 0:
    raise ValueError("DOCKER_API_TIMEOUT must be finite and positive")
if not 1 <= DOCKER_STATS_WORKERS <= 12:
    raise ValueError("DOCKER_STATS_WORKERS must be between 1 and 12")
