'use strict';

const byId = id => document.getElementById(id);
const refresh = byId('refresh');
const interval = byId('interval');
const format = new Intl.NumberFormat('zh-CN', { maximumFractionDigits: 2 });
const label = (value, unit) => `${format.format(value)} ${unit}`;
const traffic = kib => kib >= 1048576 ? label(kib / 1048576, 'GiB') :
    kib >= 1024 ? label(kib / 1024, 'MiB') : label(kib, 'KiB');
const failed = item => item.stats_status === 'unavailable' || item.mounts_available === false;
const rows = byId('grid-container');
let snapshot = null;
let timer;

function node(tag, text = '', css = '') {
    const element = document.createElement(tag);
    element.className = css;
    element.textContent = text;
    return element;
}

function meter(amount) {
    const track = node('span', '', 'meter');
    const fill = node('span');
    fill.style.width = `${Math.min(100, Math.max(0, amount))}%`;
    if (amount >= 85) fill.className = 'high';
    track.append(fill);
    return track;
}

function renderHost(item) {
    const data = [
        ['CPU', label(item.cpu_usage, '%'), `${item.cpu_limit / 100} 个逻辑核心`, item.cpu_usage],
        ['内存', label(item.memory_usage_percent, '%'), `${traffic(item.memory_usage * 1024)} / ${traffic(item.memory_limit * 1024)}`, item.memory_usage_percent],
        ['磁盘', label(item.volume_usage_percent, '%'), `${format.format(item.volume_usage)} / ${format.format(item.volume_limit)} GiB`, item.volume_usage_percent],
        ['累计接收', traffic(item.network_rx_rate), `发送 ${traffic(item.network_tx_rate)}`, null],
    ];
    byId('localhost-card').replaceChildren(...data.map(([name, value, detail, amount]) => {
        const card = node('article');
        card.append(node('span', name), node('strong', value), node('small', detail));
        if (amount !== null) card.append(meter(amount));
        return card;
    }));
}

function containerRow(item, expanded) {
    const row = node('details', '', 'container-row');
    row.dataset.id = item.id;
    row.open = expanded.has(item.id);
    const summary = node('summary', '', 'columns');
    const identity = node('span', '', 'identity');
    identity.append(node('b', item.name), node('small', item.id.slice(0, 12)));
    const running = item.state === 'running';
    const live = item.stats_status !== 'inactive' && item.stats_status !== 'unavailable';
    const state = node('span', item.state, running ? 'badge running' : 'badge');
    const cpu = node('span', live ? label(item.cpu_usage, '%') : '—', 'cpu');
    const memory = node('span', live ? traffic(item.memory_usage * 1024) : '—', 'memory');
    if (live && item.memory_limit) memory.append(meter(item.memory_usage_percent));
    const network = node('span', live ? `${traffic(item.network_rx_rate)} / ${traffic(item.network_tx_rate)}` : '—', 'network');
    summary.append(identity, state, cpu, memory, network, node('span', '', 'arrow'));
    if (item.stats_status === 'unavailable') identity.append(node('small', '暂无采样', 'warning'));
    if (item.mounts_available === false) identity.append(node('small', '挂载点读取失败', 'warning'));

    const details = node('div', '', 'details');
    const mounts = (item.volumes || []).map(m => m?.Destination).filter(Boolean);
    const paths = item.mounts_available === false ? '暂无数据' : mounts.join('、') || '无';
    details.append(node('div', `挂载点　${paths}`), node('div', `容器 ID　${item.id}`));
    if (live) {
        details.append(node('div', `内存上限　${item.memory_limit ? traffic(item.memory_limit * 1024) : '未知'}`));
        details.append(node('div', `累计收发　${label(item.network_rx_rate, 'KiB')} / ${label(item.network_tx_rate, 'KiB')}`));
    }
    row.append(summary, details);
    return row;
}

function renderList() {
    if (snapshot === null) return;
    const search = byId('query').value.trim().toLowerCase();
    const status = byId('state').value;
    const order = byId('sort').value;
    const field = { cpu: 'cpu_usage', memory: 'memory_usage', rx: 'network_rx_rate' }[order];
    const selected = snapshot.filter(item => {
        if (!`${item.name} ${item.id}`.toLowerCase().includes(search)) return false;
        if (status === 'running') return item.state === 'running';
        if (status === 'inactive') return item.state !== 'running';
        if (status === 'partial') return failed(item);
        return true;
    });
    selected.sort((a, b) => (field && b[field] - a[field]) || a.name.localeCompare(b.name, 'zh-CN', { numeric: true }));
    byId('total').textContent = `${selected.length} / ${snapshot.length}`;
    const expanded = new Set([...rows.querySelectorAll('details[open]')].map(row => row.dataset.id));
    const focus = document.activeElement.closest('details')?.dataset.id;
    const empty = snapshot.length ? '没有匹配的容器，请调整筛选条件。' : '暂无容器';
    rows.replaceChildren(...(selected.length ? selected.map(item => containerRow(item, expanded)) : [node('p', empty, 'empty')]));
    if (focus) [...rows.children].find(row => row.dataset.id === focus)?.querySelector('summary').focus({ preventScroll: true });
}

async function retrieve(endpoint, success, notice, unavailable) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 30000);
    try {
        const response = await fetch(`/api/${endpoint}`, { cache: 'no-store', signal: controller.signal });
        if (!response.ok) throw new Error();
        const payload = await response.json();
        success(payload);
        notice.textContent = '';
    } catch {
        notice.textContent = unavailable();
    } finally {
        clearTimeout(timeout);
    }
}

function schedule() {
    clearTimeout(timer);
    if (!refresh.disabled && !document.hidden && Number(interval.value)) {
        timer = setTimeout(update, Number(interval.value) * 1000);
    }
}

async function update() {
    if (refresh.disabled) return;
    clearTimeout(timer);
    refresh.disabled = true;
    refresh.textContent = '刷新中…';
    try {
        await Promise.all([
            retrieve('localhost', renderHost, byId('host-notice'), () =>
                byId('localhost-card').childElementCount ? '本机采集失败，显示上次数据。' : '无法读取本机数据，请重试。'),
            retrieve('containers', data => {
                if (!Array.isArray(data)) throw new Error();
                snapshot = data;
                renderList();
                const issues = data.filter(failed).length;
                const prefix = issues ? `${issues} 个采集异常 · ` : '';
                byId('updated').textContent = `${prefix}更新于 ${new Date().toLocaleTimeString('zh-CN')}`;
            }, byId('container-notice'), () => {
                if (snapshot === null) byId('updated').textContent = '连接失败';
                return snapshot === null ? '无法连接 Docker，请检查配置后重试。' : 'Docker 刷新失败，显示上次数据。请稍后重试。';
            }),
        ]);
    } finally {
        refresh.disabled = false;
        refresh.textContent = '刷新数据';
        schedule();
    }
}

try {
    const value = localStorage.getItem('docker-refresh');
    if ([...interval.options].some(option => option.value === value)) interval.value = value;
} catch { /* private browsing */ }
interval.addEventListener('change', () => {
    try { localStorage.setItem('docker-refresh', interval.value); } catch { /* per-tab preference */ }
    schedule();
});
document.addEventListener('visibilitychange', () => {
    if (!document.hidden && Number(interval.value)) update();
    else schedule();
});
byId('query').addEventListener('input', renderList);
for (const id of ['state', 'sort']) byId(id).addEventListener('change', renderList);
refresh.addEventListener('click', update);
update();
