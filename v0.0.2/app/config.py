# -*-  coding : utf-8 -*-
# @Time : 2024/8/7 下午6:06
# @Autor : LceAn
# @File : config.py
# @Software : PyCharm


import os


DOCKER_API_URL = os.getenv("DOCKER_API_URL", "http://127.0.0.1:2375").rstrip("/")
DOCKER_API_TIMEOUT = float(os.getenv("DOCKER_API_TIMEOUT", "5"))
