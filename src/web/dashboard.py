"""
Wiki-Guardian Web 仪表盘
提供系统状态可视化和统计信息
"""

import json
import logging
from flask import Flask, jsonify, render_template_string

from src.config import config
from src.utils.storage import KnowledgeBase
from src.pipeline.orchestrator import PipelineOrchestrator

logger = logging.getLogger(__name__)

app = Flask(__name__)

kb = KnowledgeBase()


@app.route("/")
def index():
    stats = kb.get_stats()
    return render_template_string(HTML_TEMPLATE, stats=stats)


@app.route("/api/stats")
def api_stats():
    return jsonify(kb.get_stats())


@app.route("/api/qa")
def api_qa():
    qa_list = kb.get_all_qa(active_only=True)
    return jsonify([q.to_dict() for q in qa_list])


@app.route("/api/conflicts")
def api_conflicts():
    conflicts = kb.get_conflicts(unresolved_only=False)
    return jsonify([
        {
            "id": c.id,
            "question": c.question,
            "level": c.level.value,
            "reason": c.reason,
            "detected_at": c.detected_at,
            "resolved": c.resolved,
        }
        for c in conflicts
    ])


@app.route("/api/reports")
def api_reports():
    reports = kb.get_recent_reports(20)
    return jsonify([
        {
            "timestamp": r.timestamp,
            "duration": r.duration_seconds,
            "qa_created": r.qa_pairs_created,
            "conflicts": r.conflicts_detected,
            "accuracy": r.accuracy,
            "tokens": r.tokens_consumed,
            "status": r.status,
        }
        for r in reports
    ])


@app.route("/api/pipeline/run")
def api_run_pipeline():
    orchestrator = PipelineOrchestrator()
    report = orchestrator.run_full_pipeline()
    return jsonify({
        "status": report.status,
        "documents_scanned": report.documents_scanned,
        "qa_pairs_created": report.qa_pairs_created,
        "conflicts_detected": report.conflicts_detected,
        "accuracy": report.accuracy,
        "tokens_consumed": report.tokens_consumed,
        "duration_seconds": report.duration_seconds,
    })


def start_dashboard(host: str = None, port: int = None):
    """启动仪表盘"""
    host = host or config.DASHBOARD_HOST
    port = port or config.DASHBOARD_PORT
    logger.info(f"启动 Web 仪表盘: http://{host}:{port}")
    app.run(host=host, port=port, debug=False)


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Wiki-Guardian Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0f172a; color: #e2e8f0; min-height: 100vh;
        }
        .header {
            background: linear-gradient(135deg, #1e293b, #334155);
            padding: 24px 40px; border-bottom: 1px solid #475569;
        }
        .header h1 { font-size: 24px; color: #f1f5f9; }
        .header p { color: #94a3b8; font-size: 14px; margin-top: 4px; }
        .container { max-width: 1200px; margin: 0 auto; padding: 24px; }
        .stats-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 16px; margin-bottom: 32px; }
        .stat-card {
            background: #1e293b; border-radius: 12px; padding: 20px;
            border: 1px solid #334155;
        }
        .stat-card .label { font-size: 12px; color: #94a3b8; text-transform: uppercase; letter-spacing: 1px; }
        .stat-card .value { font-size: 32px; font-weight: bold; margin-top: 8px; color: #38bdf8; }
        .stat-card .value.green { color: #4ade80; }
        .stat-card .value.yellow { color: #fbbf24; }
        .stat-card .value.pink { color: #f472b6; }
        .charts-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 32px; }
        .chart-card {
            background: #1e293b; border-radius: 12px; padding: 20px;
            border: 1px solid #334155;
        }
        .chart-card h3 { font-size: 14px; color: #94a3b8; margin-bottom: 16px; }
        .actions { margin-bottom: 32px; }
        .btn {
            background: #3b82f6; color: white; border: none; padding: 12px 24px;
            border-radius: 8px; font-size: 14px; cursor: pointer;
            transition: background 0.2s;
        }
        .btn:hover { background: #2563eb; }
        .btn:disabled { opacity: 0.5; cursor: not-allowed; }
        .status { margin-top: 12px; padding: 12px; border-radius: 8px; display: none; }
        .status.success { display: block; background: #166534; color: #bbf7d0; }
        .status.error { display: block; background: #7f1d1d; color: #fecaca; }
        .footer { text-align: center; padding: 24px; color: #475569; font-size: 12px; }
        @media (max-width: 768px) {
            .charts-grid { grid-template-columns: 1fr; }
            .header { padding: 16px 20px; }
            .container { padding: 16px; }
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🛡 Wiki-Guardian</h1>
        <p>企业级动态知识库自愈系统 · 多 Agent 协作流水线</p>
    </div>
    <div class="container">
        <div class="stats-grid">
            <div class="stat-card">
                <div class="label">知识库 Q&A</div>
                <div class="value">{{ stats.total_qa }}</div>
            </div>
            <div class="stat-card">
                <div class="label">当前准确率</div>
                <div class="value green">{{ "%.1f"|format(stats.accuracy * 100) }}%</div>
            </div>
            <div class="stat-card">
                <div class="label">冲突检测</div>
                <div class="value yellow">{{ stats.total_conflicts }}</div>
            </div>
            <div class="stat-card">
                <div class="label">累计 Token</div>
                <div class="value pink">{{ "{:,}".format(stats.total_tokens) }}</div>
            </div>
        </div>

        <div class="actions">
            <button class="btn" onclick="runPipeline()">▶ 运行完整流水线</button>
            <div id="pipeline-status" class="status"></div>
        </div>

        <div class="charts-grid">
            <div class="chart-card">
                <h3>准确率趋势</h3>
                <canvas id="accuracyChart"></canvas>
            </div>
            <div class="chart-card">
                <h3>流水线统计</h3>
                <canvas id="pipelineChart"></canvas>
            </div>
        </div>

        <div style="text-align:center;color:#64748b;padding:20px;border:1px dashed #334155;border-radius:12px;">
            <p>流水线运行数据会在此处展示</p>
            <p style="font-size:12px;margin-top:4px;">点击上方按钮运行完整流水线以生成数据</p>
        </div>
    </div>
    <div class="footer">Wiki-Guardian · Multi-Agent Knowledge System</div>

    <script>
        async function runPipeline() {
            const btn = document.querySelector('.btn');
            const status = document.getElementById('pipeline-status');
            btn.disabled = true;
            status.className = 'status';
            status.textContent = '⏳ 流水线运行中...';
            status.style.display = 'block';

            try {
                const res = await fetch('/api/pipeline/run');
                const data = await res.json();
                status.className = 'status success';
                status.innerHTML = '✅ 流水线完成：'
                    + '扫描 ' + data.documents_scanned + ' 文档 | '
                    + '创建 ' + data.qa_pairs_created + ' Q&A | '
                    + '冲突 ' + data.conflicts_detected + ' | '
                    + '准确率 ' + (data.accuracy * 100).toFixed(1) + '% | '
                    + '耗时 ' + data.duration_seconds + 's';
                setTimeout(() => location.reload(), 2000);
            } catch (e) {
                status.className = 'status error';
                status.textContent = '❌ 运行失败: ' + e.message;
            } finally {
                btn.disabled = false;
            }
        }

        async function loadCharts() {
            try {
                const res = await fetch('/api/reports');
                const reports = await res.json();
                if (reports.length === 0) return;

                const labels = reports.map(r => r.timestamp.slice(5, 16)).reverse();
                const accuracy = reports.map(r => r.accuracy * 100).reverse();
                const qaData = reports.map(r => r.qa_created).reverse();
                const conflictData = reports.map(r => r.conflicts).reverse();

                new Chart(document.getElementById('accuracyChart'), {
                    type: 'line',
                    data: {
                        labels,
                        datasets: [{
                            label: '准确率 (%)',
                            data: accuracy,
                            borderColor: '#4ade80',
                            backgroundColor: 'rgba(74,222,128,0.1)',
                            fill: true,
                            tension: 0.4,
                        }]
                    },
                    options: {
                        responsive: true,
                        plugins: { legend: { labels: { color: '#94a3b8' } } },
                        scales: {
                            x: { ticks: { color: '#64748b' } },
                            y: { ticks: { color: '#64748b' }, min: 0, max: 100 }
                        }
                    }
                });

                new Chart(document.getElementById('pipelineChart'), {
                    type: 'bar',
                    data: {
                        labels,
                        datasets: [
                            { label: '新 Q&A', data: qaData, backgroundColor: '#3b82f6' },
                            { label: '冲突', data: conflictData, backgroundColor: '#fbbf24' },
                        ]
                    },
                    options: {
                        responsive: true,
                        plugins: { legend: { labels: { color: '#94a3b8' } } },
                        scales: {
                            x: { ticks: { color: '#64748b' } },
                            y: { ticks: { color: '#64748b' } }
                        }
                    }
                });
            } catch (e) {
                console.error('Failed to load charts:', e);
            }
        }
        loadCharts();
    </script>
</body>
</html>
"""
