# -*-  coding : utf-8 -*-
# @Time : 2024/8/7 下午6:01
# @Autor : LceAn
# @File : main.py
# @Software : PyCharm


import requests
from flask import jsonify, render_template

from app.models import get_container_info, get_localhost_info



def init_route(app):
    @app.route('/')
    def index():
        return render_template('index.html')


    @app.route('/api/localhost', methods=['GET'])
    def get_localhost():
        localhost_info = get_localhost_info()
        return jsonify(localhost_info)


    @app.route('/api/containers', methods=['GET'])
    def list_containers():
        try:
            container_info = get_container_info()
            return jsonify(container_info)
        except requests.RequestException as error:
            app.logger.warning("Docker API unavailable: %s", error)
            return jsonify({
                "error": "docker_api_unavailable",
                "message": "无法连接 Docker API，请检查地址和访问权限。",
            }), 503
