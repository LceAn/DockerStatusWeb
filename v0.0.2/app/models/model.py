# -*-  coding : utf-8 -*-
# @Time : 2024/4/18 19:58
# @Autor : LceAn
# @File : model.py
# @Software : PyCharm

from concurrent.futures import ThreadPoolExecutor
import math

import psutil
import requests


from app.config import DOCKER_API_TIMEOUT, DOCKER_API_URL, DOCKER_STATS_WORKERS


def _get_json(session, path):
    response = session.get(
        f"{DOCKER_API_URL}{path}", timeout=DOCKER_API_TIMEOUT
    )
    response.raise_for_status()
    return response.json()


def _metrics(stats):
    current = stats.get("cpu_stats") or {}
    previous = stats.get("precpu_stats") or {}
    cpus = current.get("online_cpus") or len((current.get("cpu_usage") or {}).get("percpu_usage") or []) or 1
    cpu = 0.0
    total = (current.get("cpu_usage") or {}).get("total_usage")
    last = (previous.get("cpu_usage") or {}).get("total_usage")
    previous_system = previous.get("system_cpu_usage") or 0
    delta = (current.get("system_cpu_usage") or 0) - previous_system
    if total is not None and last is not None and previous_system > 0 and delta > 0:
        cpu = max(0, total - last) / delta * cpus * 100

    memory = stats.get("memory_stats") or {}
    usage = (memory.get("usage") or 0) / 1024 ** 2
    limit = (memory.get("limit") or 0) / 1024 ** 2
    interfaces = (stats.get("networks") or {}).values()
    rx = sum((item or {}).get("rx_bytes") or 0 for item in interfaces)
    tx = sum((item or {}).get("tx_bytes") or 0 for item in interfaces)
    if not all(math.isfinite(v) and v >= 0 for v in (cpu, cpus, usage, limit, rx, tx)):
        raise ValueError("Invalid Docker metric")
    return {
        "cpu_usage": round(cpu, 2), "cpu_limit": cpus * 100,
        "memory_usage": round(usage, 2), "memory_limit": round(limit, 2),
        "memory_usage_percent": round(100 * usage / limit, 2) if limit else 0.0,
        "network_rx_rate": round(rx / 1024, 2), "network_tx_rate": round(tx / 1024, 2),
        "rx_bytes": round(rx / 1024 ** 3, 2), "tx_bytes": round(tx / 1024 ** 3, 2),
    }


def _sample(session, container):
    identifier = container["Id"]
    names = container.get("Names") or []
    name = names[0].lstrip("/") if isinstance(names, list) and names and isinstance(names[0], str) else ""
    state = container.get("State") or "unknown"
    status = "inactive"
    metrics = _metrics({})
    if state not in ("exited", "dead", "created", "removing"):
        try:
            raw = _get_json(session, f"/containers/{identifier}/stats?stream=false")
            metrics = _metrics(raw)
            status = "ok" if raw else "unavailable"
        except (requests.RequestException, ValueError, AttributeError, TypeError, OverflowError):
            # The container may have disappeared since the listing.
            status = "unavailable"

    # Newer engines include Mounts in the listing, including an empty array.
    mounts = container.get("Mounts")
    if not isinstance(mounts, list):
        try:
            details = _get_json(session, f"/containers/{identifier}/json")
            mounts = details.get("Mounts") if isinstance(details, dict) else None
        except (requests.RequestException, ValueError):
            mounts = None
    return {
        "id": identifier, "name": name or identifier[:12], "state": state,
        "stats_status": status, "mounts_available": isinstance(mounts, list),
        "volumes": mounts if isinstance(mounts, list) else [],
        # Retain the original API shape for clients that consume volume placeholders.
        "volume_usage": 0, "volume_limit": 1, "volume_usage_percent": 0,
        **metrics,
    }


def get_container_info(session=requests, workers=DOCKER_STATS_WORKERS):
    """Collect a bounded number of samples at a time in Docker listing order."""
    containers = _get_json(session, "/containers/json?all=true")
    if not isinstance(containers, list) or any(
        not isinstance(row, dict) or not isinstance(row.get("Id"), str) or not row["Id"]
        or not isinstance(row.get("State", ""), str) for row in containers
    ):
        raise ValueError("Docker returned an invalid container listing")
    if workers == 1 or len(containers) < 2:
        return [_sample(session, row) for row in containers]
    with ThreadPoolExecutor(max_workers=min(workers, 12, len(containers))) as pool:
        return list(pool.map(lambda row: _sample(session, row), containers))


def get_localhost_info():
    cpu_usage_percent = psutil.cpu_percent(interval=0.2)
    cpu_count = psutil.cpu_count(logical=True) or 1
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
