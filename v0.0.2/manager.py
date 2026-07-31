# -*-  coding : utf-8 -*-
# @Time : 2024/8/7 下午5:58
# @Autor : LceAn
# @File : manager.py
# @Software : PyCharm


import os

from app import initapp

app = initapp()

if __name__ == '__main__':
    app.run(
        host=os.getenv("FLASK_HOST", "127.0.0.1"),
        port=int(os.getenv("FLASK_PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "false").lower() in {"1", "true", "yes"},
    )
