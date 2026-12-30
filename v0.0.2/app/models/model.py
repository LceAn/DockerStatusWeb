# -*-  coding : utf-8 -*-
# @Time : 2024/4/18 19:58
# @Autor : LceAn
# @File : model.py
# @Software : PyCharm

import psutil
import requests


from app.config import DOCKER_API_TIMEOUT, DOCKER_API_URL


def _get_json(session, path):
    response = session.get(
        f"{DOCKER_API_URL}{path}", timeout=DOCKER_API_TIMEOUT
    )
    response.raise_for_status()
    return response.json()


def get_container_info(session=requests):
    containers = _get_json(session, "/containers/json?all=true")
    container_info_list = []
    for container in containers:
        container_id = container['Id']
        names = container.get("Names") or []
        container_name = names[0].lstrip("/") if names else container_id[:12]
        state = container.get("State") or "unknown"
        stats = {}
        if state not in {"exited", "dead", "created", "removing"}:
            stats = _get_json(
                session, f"/containers/{container_id}/stats?stream=false"
            ) or {}

        current = stats.get("cpu_stats") or {}
        previous = stats.get("precpu_stats") or {}
        num_cpus = current.get("online_cpus") or 1
        cpu_usage_percent = 0.0
        current_total = (current.get("cpu_usage") or {}).get("total_usage")
        previous_total = (previous.get("cpu_usage") or {}).get("total_usage")
        previous_system = previous.get("system_cpu_usage") or 0
        delta = (current.get("system_cpu_usage") or 0) - previous_system
        if (current_total is not None and previous_total is not None
                and previous_system > 0 and delta > 0):
            cpu_usage_percent = max(0, current_total - previous_total) / delta * num_cpus * 100

        memory = stats.get("memory_stats") or {}
        memory_usage = (memory.get("usage") or 0) / (1024 ** 2)
        memory_limit = (memory.get("limit") or 0) / (1024 ** 2)
        memory_usage_percent = (memory_usage / memory_limit) * 100.0 if memory_limit > 0 else 0.0

        # 获取卷使用情况
        container_details = _get_json(session, f"/containers/{container_id}/json")
        volumes = container_details.get('Mounts') or []
        volume_usage_percent = 0  # 假设卷使用百分比
        volume_usage = 0  # 假设卷使用量
        volume_limit = 1  # 假设卷最大值

        # 获取网络信息
        network_io = stats.get('networks') or {}
        rx_bytes = sum((interface.get('rx_bytes') or 0) for interface in network_io.values())
        tx_bytes = sum((interface.get('tx_bytes') or 0) for interface in network_io.values())
        rx_rate = rx_bytes / 1024  # 累计 KiB，保留原 API 字段名
        tx_rate = tx_bytes / 1024  # 累计 KiB，保留原 API 字段名

        container_info = {
            'id': container_id,
            'name': container_name,
            'state': state,
            'cpu_usage': round(cpu_usage_percent, 2),
            'cpu_limit': num_cpus * 100,  # 假设每个CPU的最大值为100%
            'memory_usage': round(memory_usage, 2),
            'memory_limit': round(memory_limit, 2),
            'memory_usage_percent': round(memory_usage_percent, 2),
            'volume_usage': volume_usage,
            'volume_limit': volume_limit,
            'volume_usage_percent': round(volume_usage_percent, 2),
            'network_rx_rate': round(rx_rate, 2),
            'network_tx_rate': round(tx_rate, 2),
            'rx_bytes': round(rx_bytes / (1024 ** 3), 2),  # 转换为GB
            'tx_bytes': round(tx_bytes / (1024 ** 3), 2),  # 转换为GB
            'volumes': volumes
        }
        container_info_list.append(container_info)

    return container_info_list



def get_localhost_info():
    cpu_usage_percent = psutil.cpu_percent(interval=1)
    cpu_count = psutil.cpu_count(logical=True)
    memory_info = psutil.virtual_memory()
    memory_usage = memory_info.used / (1024 ** 2)  # 转换为MB
    memory_limit = memory_info.total / (1024 ** 2)  # 转换为MB
    memory_usage_percent = memory_info.percent

    # 获取硬盘使用情况
    disk_info = psutil.disk_usage('/')
    volume_usage = disk_info.used / (1024 ** 3)  # 转换为GB
    volume_limit = disk_info.total / (1024 ** 3)  # 转换为GB
    volume_usage_percent = disk_info.percent

    # 获取网络信息
    net_io = psutil.net_io_counters()
    rx_bytes = net_io.bytes_recv
    tx_bytes = net_io.bytes_sent
    rx_rate = rx_bytes / 1024  # 累计 KiB，保留原 API 字段名
    tx_rate = tx_bytes / 1024  # 累计 KiB，保留原 API 字段名

    localhost_info = {
        'id': 'localhost',
        'name': 'Localhost',
        'cpu_usage': round(cpu_usage_percent, 2),
        'cpu_limit': cpu_count * 100,  # 假设每个CPU的最大值为100%
        'memory_usage': round(memory_usage, 2),
        'memory_limit': round(memory_limit, 2),
        'memory_usage_percent': round(memory_usage_percent, 2),
        'volume_usage': round(volume_usage, 2),
        'volume_limit': round(volume_limit, 2),
        'volume_usage_percent': round(volume_usage_percent, 2),
        'network_rx_rate': round(rx_rate, 2),
        'network_tx_rate': round(tx_rate, 2),
        'rx_bytes': round(rx_bytes / (1024 ** 3), 2),  # 转换为GB
        'tx_bytes': round(tx_bytes / (1024 ** 3), 2)  # 转换为GB
    }

    return localhost_info
