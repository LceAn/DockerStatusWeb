# -*-  coding : utf-8 -*-
# @Time : 2024/8/7 下午6:01
# @Autor : LceAn
# @File : main.py
# @Software : PyCharm


from threading import Lock
from time import monotonic

import requests
from flask import jsonify, render_template

from app.models import get_container_info, get_localhost_info



def _snapshot(collect, seconds=2):
    """Share successful samples between simultaneous readers in this process."""
    lock = Lock()
    cached = None
    expires = 0

    def current():
        nonlocal cached, expires
        with lock:
            if cached is None or monotonic() >= expires:
                cached = collect()
                expires = monotonic() + seconds
            return cached

    return current


def init_route(app):
    host = _snapshot(lambda: get_localhost_info())
    containers = _snapshot(lambda: get_container_info())

    @app.route('/')
    def index():
        return render_template('index.html')


    @app.route('/api/localhost', methods=['GET'])
    def get_localhost():
        localhost_info = host()
        return jsonify(localhost_info)


    @app.route('/api/containers', methods=['GET'])
    def list_containers():
        try:
            container_info = containers()
            return jsonify(container_info)
        except (requests.RequestException, ValueError) as error:
            app.logger.warning("Docker API unavailable: %s", type(error).__name__)
            return jsonify({
                "error": "docker_api_unavailable",
                "message": "无法连接 Docker API，请检查地址和访问权限。",
            }), 503
