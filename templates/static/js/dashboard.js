/**
 * 影像危急值贝叶斯推断系统 - Web看板JavaScript交互逻辑
 */

// 全局变量
let currentAlerts = [];
let probabilityChart = null;
let autoRefreshInterval = null;

// API 基础地址
const API_BASE = '';

// ==================== 初始化 ====================

document.addEventListener('DOMContentLoaded', () => {
    refreshAll();
    startAutoRefresh();
});

// ==================== 刷新与连接状态 ====================

/**
 * 刷新所有数据
 */
function refreshAll() {
    fetchStats();
    fetchAlerts();
    checkHealth();
}

/**
 * 检查API连接状态
 */
async function checkHealth() {
    try {
        const response = await fetch(`${API_BASE}/api/health`);
        if (response.ok) {
            updateConnectionStatus(true);
        } else {
            updateConnectionStatus(false);
        }
    } catch (e) {
        updateConnectionStatus(false);
    }
}

/**
 * 更新连接状态指示器
 * @param {boolean} connected - 是否已连接
 */
function updateConnectionStatus(connected) {
    const statusEl = document.getElementById('connectionStatus');
    const dot = statusEl.querySelector('.status-dot');
    const text = statusEl.querySelector('.status-text');

    if (connected) {
        dot.className = 'status-dot status-connected';
        text.textContent = '已连接';
    } else {
        dot.className = 'status-dot status-disconnected';
        text.textContent = '未连接';
    }
}

// ==================== 统计数据 ====================

/**
 * 获取并渲染统计数据
 */
async function fetchStats() {
    try {
        const response = await fetch(`${API_BASE}/api/stats/overview`);
        const data = await response.json();

        document.getElementById('totalUnconfirmed').textContent = data.total || 0;
        document.getElementById('highRiskCount').textContent = data.by_risk_level?.critical || 0;
        document.getElementById('mediumRiskCount').textContent =
            (data.by_risk_level?.high || 0) + (data.by_risk_level?.medium || 0);
        document.getElementById('confirmedCount').textContent = data.total_confirmed || 0;

        // 更新科室下拉选项
        updateDeptOptions(data.by_department);

    } catch (e) {
        console.error('获取统计失败:', e);
    }
}

/**
 * 更新科室选项
 * @param {Object} departments - 科室统计数据
 */
function updateDeptOptions(departments) {
    if (!departments) return;

    const select = document.getElementById('deptFilter');
    const examSelect = document.getElementById('examSelect');

    // 保存当前值
    const currentValue = select.value;

    // 清空并重填
    select.innerHTML = '<option value="">全部科室</option>';
    examSelect.innerHTML = '<option value="">-- 选择检查记录 --</option>';

    Object.keys(departments).sort().forEach(dept => {
        if (dept && dept !== 'undefined') {
            select.innerHTML += `<option value="${dept}">${dept} (${departments[dept]})</option>`;
        }
    });

    // 恢复选择
    if (currentValue) {
        select.value = currentValue;
    }
}

// ==================== 告警列表 ====================

/**
 * 从API获取告警列表并渲染表格
 * @param {Object} params - 查询参数
 */
async function fetchAlerts(params) {
    // 从页面控件获取筛选参数
    const threshold = document.getElementById('thresholdFilter')?.value || '0.3';
    const dept = document.getElementById('deptFilter')?.value || '';
    const risk = document.getElementById('riskFilter')?.value || '';
    const windowMinutes = document.getElementById('windowFilter')?.value || '0';

    // 构建URL
    let url = `${API_BASE}/api/alerts?threshold=${threshold}`;
    if (dept) url += `&dept=${encodeURIComponent(dept)}`;
    if (risk) url += `&risk_level=${risk}`;
    if (windowMinutes) url += `&window_minutes=${windowMinutes}`;

    try {
        const response = await fetch(url);
        const data = await response.json();

        currentAlerts = data.alerts || [];
        renderAlertsTable(currentAlerts);
        updateExamSelect(currentAlerts);

    } catch (e) {
        console.error('获取告警失败:', e);
        const tbody = document.getElementById('alertsTableBody');
        if (tbody) {
            tbody.innerHTML = '<tr class="error-row"><td colspan="9">加载失败，请检查API连接</td></tr>';
        }
    }
}

/**
 * 渲染告警表格
 * @param {Array} alerts - 告警列表
 */
function renderAlertsTable(alerts) {
    const tbody = document.getElementById('alertsTableBody');

    if (!alerts || alerts.length === 0) {
        tbody.innerHTML = '<tr class="empty-row"><td colspan="9">暂无告警记录</td></tr>';
        return;
    }

    tbody.innerHTML = alerts.map(alert => {
        const riskClass = getRiskClass(alert.risk_level);
        const probPercent = (alert.posterior_prob * 100).toFixed(1);
        const elapsedHours = (alert.elapsed_minutes / 60).toFixed(1);

        return `
            <tr class="alert-row ${riskClass}">
                <td class="cell-patient-id">${escapeHtml(alert.patient_id)}</td>
                <td class="cell-exam-type">${escapeHtml(alert.exam_type || '-')}</td>
                <td class="cell-critical-value">${escapeHtml(alert.critical_value || '-')}</td>
                <td class="cell-dept">${escapeHtml(alert.dept_name || '-')}</td>
                <td class="cell-doctor">${escapeHtml(alert.doctor_id || '-')}</td>
                <td class="cell-prob">
                    <div class="prob-bar-container">
                        <div class="prob-bar ${riskClass}" style="width: ${probPercent}%"></div>
                        <span class="prob-text">${probPercent}%</span>
                    </div>
                </td>
                <td class="cell-risk">
                    <span class="risk-badge ${riskClass}">${getRiskLabel(alert.risk_level)}</span>
                </td>
                <td class="cell-elapsed">${elapsedHours} 小时</td>
                <td class="cell-actions">
                    <button class="btn-confirm" onclick="confirmAlert('${escapeHtml(alert.exam_id)}')">确认</button>
                    <button class="btn-view" onclick="viewChart('${escapeHtml(alert.exam_id)}')">查看曲线</button>
                </td>
            </tr>
        `;
    }).join('');
}

/**
 * HTML转义防止XSS
 * @param {string} text - 原始文本
 * @returns {string} 转义后的文本
 */
function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

/**
 * 更新检查选择下拉框
 * @param {Array} alerts - 告警列表
 */
function updateExamSelect(alerts) {
    const select = document.getElementById('examSelect');
    if (!select) return;

    const currentValue = select.value;

    select.innerHTML = '<option value="">-- 选择检查记录 --</option>';

    alerts.forEach(alert => {
        const label = `${alert.exam_id} - ${alert.patient_id} - ${alert.exam_type || '未知'}`;
        select.innerHTML += `<option value="${escapeHtml(alert.exam_id)}">${escapeHtml(label)}</option>`;
    });

    if (currentValue) {
        select.value = currentValue;
    }
}

// ==================== 筛选功能 ====================

/**
 * 应用筛选功能（按科室/风险等级/时间窗口筛选，调用API重新查询）
 */
function applyFilters() {
    fetchAlerts();
}

// ==================== 确认功能 ====================

/**
 * 确认告警
 * @param {string} examId - 检查ID
 */
async function confirmAlert(examId) {
    if (!confirm('确认该告警已处理?')) return;

    try {
        const response = await fetch(`${API_BASE}/api/confirm/${examId}`, {
            method: 'POST'
        });
        const data = await response.json();

        if (data.success) {
            alert('已确认');
            refreshAll();
        } else {
            alert('确认失败: ' + (data.message || '未知错误'));
        }
    } catch (e) {
        alert('确认失败: ' + e.message);
    }
}

// ==================== 图表功能 ====================

/**
 * 查看曲线
 * @param {string} examId - 检查ID
 */
function viewChart(examId) {
    const examSelect = document.getElementById('examSelect');
    if (examSelect) {
        examSelect.value = examId;
    }
    loadChartData();
    document.querySelector('.chart-section')?.scrollIntoView({ behavior: 'smooth' });
}

/**
 * 获取并渲染后验概率时间序列Chart图
 * @param {string} examId - 检查ID（可选，从下拉框获取）
 */
async function fetchTimeline(examId) {
    if (!examId) {
        examId = document.getElementById('examSelect')?.value;
    }
    if (examId) {
        await loadChartDataForExam(examId);
    }
}

/**
 * 加载图表数据
 */
async function loadChartData() {
    const examId = document.getElementById('examSelect')?.value;
    if (!examId) {
        const placeholder = document.getElementById('chartPlaceholder');
        if (placeholder) placeholder.style.display = 'block';
        return;
    }

    await loadChartDataForExam(examId);
}

/**
 * 根据检查ID加载曲线数据
 * @param {string} examId - 检查ID
 */
async function loadChartDataForExam(examId) {
    const placeholder = document.getElementById('chartPlaceholder');
    if (placeholder) placeholder.style.display = 'none';

    try {
        const response = await fetch(`${API_BASE}/api/infer/${examId}/curve`);
        const data = await response.json();

        if (!data.found) {
            alert('未找到该检查的曲线数据');
            return;
        }

        renderProbabilityChart(data.curve, data);

    } catch (e) {
        console.error('加载曲线失败:', e);
    }
}

/**
 * 渲染概率图表
 * @param {Array} curve - 概率曲线数据
 * @param {Object} meta - 元数据
 */
function renderProbabilityChart(curve, meta) {
    const canvas = document.getElementById('probabilityChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');

    if (probabilityChart) {
        probabilityChart.destroy();
    }

    const labels = curve.map(p => p.time_minutes);
    const values = curve.map(p => p.prob * 100);

    probabilityChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: '后验概率 (%)',
                data: values,
                borderColor: '#3b82f6',
                backgroundColor: 'rgba(59, 130, 246, 0.1)',
                fill: true,
                tension: 0.4,
                pointRadius: 4,
                pointBackgroundColor: '#3b82f6'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                title: {
                    display: true,
                    text: `检查 ${meta.exam_id} 后验概率变化曲线 (当前: ${(meta.current_prob * 100).toFixed(1)}%)`,
                    font: { size: 14 }
                },
                legend: {
                    display: true,
                    position: 'top'
                }
            },
            scales: {
                x: {
                    title: {
                        display: true,
                        text: '等待时间 (分钟)'
                    },
                    grid: {
                        color: 'rgba(255,255,255,0.1)'
                    }
                },
                y: {
                    title: {
                        display: true,
                        text: '后验概率 (%)'
                    },
                    min: 0,
                    max: 100,
                    grid: {
                        color: 'rgba(255,255,255,0.1)'
                    }
                }
            }
        }
    });
}

// ==================== 自动刷新 ====================

/**
 * 自动刷新功能
 * @param {number} intervalMs - 刷新间隔（毫秒），默认60000
 */
function startAutoRefresh(intervalMs) {
    if (intervalMs === undefined) {
        intervalMs = 60000; // 默认60秒
    }

    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
    }

    autoRefreshInterval = setInterval(() => {
        refreshAll();
    }, intervalMs);
}

/**
 * 停止自动刷新
 */
function stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
    }
}

// ==================== 工具函数 ====================

/**
 * 获取风险等级样式类
 * @param {string} riskLevel - 风险等级
 * @returns {string} CSS类名
 */
function getRiskClass(riskLevel) {
    const map = {
        'critical': 'risk-critical',
        'high': 'risk-high',
        'medium': 'risk-medium',
        'low': 'risk-low'
    };
    return map[riskLevel] || 'risk-low';
}

/**
 * 获取风险等级标签
 * @param {string} riskLevel - 风险等级
 * @returns {string} 标签文本
 */
function getRiskLabel(riskLevel) {
    const map = {
        'critical': '极高',
        'high': '高',
        'medium': '中',
        'low': '低'
    };
    return map[riskLevel] || '未知';
}