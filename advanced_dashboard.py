# advanced_dashboard.py - Advanced RL Decision Layer Dashboard

from flask import Flask, render_template_string, jsonify, request
from rl_decision_layer import RLDecisionLayer
import json
from datetime import datetime, timedelta
import random

app = Flask(__name__)
rl = RLDecisionLayer()

# Advanced data storage
action_history = []
reward_history = []
safety_violations = []
performance_metrics = {
    'response_times': [],
    'success_rates': [],
    'env_usage': {'dev': 0, 'staging': 0, 'prod': 0}
}

ADVANCED_DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Advanced RL Decision Layer Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #0f1419; color: #fff; }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; text-align: center; }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 20px; }
        .card { background: #1e2328; border-radius: 12px; padding: 20px; box-shadow: 0 8px 32px rgba(0,0,0,0.3); border: 1px solid #333; }
        .card h3 { color: #64b5f6; margin-bottom: 15px; display: flex; align-items: center; }
        .metric-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 15px; }
        .metric { text-align: center; background: #2a2f36; padding: 15px; border-radius: 8px; }
        .metric-value { font-size: 2em; font-weight: bold; color: #4caf50; }
        .metric-label { color: #aaa; font-size: 0.9em; }
        .status-indicator { width: 12px; height: 12px; border-radius: 50%; display: inline-block; margin-right: 8px; }
        .status-online { background: #4caf50; }
        .status-warning { background: #ff9800; }
        .status-error { background: #f44336; }
        .control-panel { background: #2a2f36; padding: 20px; border-radius: 8px; margin: 20px 0; }
        .form-group { display: flex; gap: 10px; align-items: center; margin: 10px 0; }
        input, select, button { padding: 10px; border: 1px solid #555; border-radius: 6px; background: #1e2328; color: #fff; }
        button { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border: none; cursor: pointer; transition: all 0.3s; }
        button:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4); }
        .log-entry { padding: 8px 12px; margin: 5px 0; border-radius: 6px; font-family: monospace; font-size: 0.9em; }
        .log-success { background: rgba(76, 175, 80, 0.2); border-left: 4px solid #4caf50; }
        .log-warning { background: rgba(255, 152, 0, 0.2); border-left: 4px solid #ff9800; }
        .log-error { background: rgba(244, 67, 54, 0.2); border-left: 4px solid #f44336; }
        .chart-container { position: relative; height: 300px; }
        .alert { padding: 15px; border-radius: 8px; margin: 10px 0; }
        .alert-danger { background: rgba(244, 67, 54, 0.2); border: 1px solid #f44336; }
        .alert-warning { background: rgba(255, 152, 0, 0.2); border: 1px solid #ff9800; }
        .alert-success { background: rgba(76, 175, 80, 0.2); border: 1px solid #4caf50; }
        .tabs { display: flex; border-bottom: 2px solid #333; margin-bottom: 20px; }
        .tab { padding: 12px 24px; cursor: pointer; border-bottom: 2px solid transparent; transition: all 0.3s; }
        .tab.active { border-bottom-color: #667eea; color: #667eea; }
        .tab-content { display: none; }
        .tab-content.active { display: block; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🤖 Advanced RL Decision Layer Dashboard</h1>
        <p>Real-time Monitoring & Analytics</p>
    </div>

    <div class="container">
        <!-- System Status -->
        <div class="card">
            <h3><span class="status-indicator status-online"></span>System Status</h3>
            <div class="metric-grid">
                <div class="metric">
                    <div class="metric-value" id="uptime">99.9%</div>
                    <div class="metric-label">Uptime</div>
                </div>
                <div class="metric">
                    <div class="metric-value" id="total-requests">0</div>
                    <div class="metric-label">Total Requests</div>
                </div>
                <div class="metric">
                    <div class="metric-value" id="success-rate">0%</div>
                    <div class="metric-label">Success Rate</div>
                </div>
                <div class="metric">
                    <div class="metric-value" id="avg-latency">0ms</div>
                    <div class="metric-label">Avg Latency</div>
                </div>
            </div>
        </div>

        <!-- Control Panel -->
        <div class="control-panel">
            <h3>🎮 Action Control Panel</h3>
            <div class="form-group">
                <input type="text" id="app-id" placeholder="Application ID" value="prod-app-001">
                <select id="env">
                    <option value="dev">Development</option>
                    <option value="staging">Staging</option>
                    <option value="prod">Production</option>
                </select>
                <select id="action-type">
                    <option value="noop">No Operation</option>
                    <option value="restart">Restart Service</option>
                    <option value="scale_up">Scale Up</option>
                    <option value="scale_down">Scale Down</option>
                </select>
                <button onclick="executeAction()">🚀 Execute</button>
                <button onclick="simulateLoad()">⚡ Simulate Load</button>
            </div>
            <div id="execution-result"></div>
        </div>

        <!-- Tabs -->
        <div class="tabs">
            <div class="tab active" onclick="showTab('analytics')">📊 Analytics</div>
            <div class="tab" onclick="showTab('monitoring')">📈 Monitoring</div>
            <div class="tab" onclick="showTab('logs')">📋 Logs</div>
            <div class="tab" onclick="showTab('safety')">🛡️ Safety</div>
        </div>

        <!-- Analytics Tab -->
        <div id="analytics" class="tab-content active">
            <div class="grid">
                <div class="card">
                    <h3>📈 Reward Trends</h3>
                    <div class="chart-container">
                        <canvas id="rewardChart"></canvas>
                    </div>
                </div>
                <div class="card">
                    <h3>🎯 Action Distribution</h3>
                    <div class="chart-container">
                        <canvas id="actionChart"></canvas>
                    </div>
                </div>
            </div>
        </div>

        <!-- Monitoring Tab -->
        <div id="monitoring" class="tab-content">
            <div class="grid">
                <div class="card">
                    <h3>⚡ Performance Metrics</h3>
                    <div class="chart-container">
                        <canvas id="performanceChart"></canvas>
                    </div>
                </div>
                <div class="card">
                    <h3>🌍 Environment Usage</h3>
                    <div class="chart-container">
                        <canvas id="envChart"></canvas>
                    </div>
                </div>
            </div>
        </div>

        <!-- Logs Tab -->
        <div id="logs" class="tab-content">
            <div class="card">
                <h3>📋 Real-time Activity Logs</h3>
                <div id="activity-logs" style="max-height: 400px; overflow-y: auto;"></div>
            </div>
        </div>

        <!-- Safety Tab -->
        <div id="safety" class="tab-content">
            <div class="grid">
                <div class="card">
                    <h3>🛡️ Safety Violations</h3>
                    <div id="safety-alerts"></div>
                </div>
                <div class="card">
                    <h3>⚠️ Rate Limiting Status</h3>
                    <div id="rate-limits"></div>
                </div>
            </div>
        </div>
    </div>

    <script>
        let charts = {};
        
        function showTab(tabName) {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
            event.target.classList.add('active');
            document.getElementById(tabName).classList.add('active');
        }

        function executeAction() {
            const spec = {
                app_id: document.getElementById('app-id').value,
                env: document.getElementById('env').value,
                action: {type: document.getElementById('action-type').value}
            };
            
            fetch('/api/execute', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(spec)
            })
            .then(r => r.json())
            .then(data => {
                const result = document.getElementById('execution-result');
                if (data.success) {
                    result.innerHTML = `<div class="alert alert-success">✅ Executed: ${data.result.action.type} (Reward: ${data.reward})</div>`;
                } else {
                    result.innerHTML = `<div class="alert alert-danger">❌ Failed: ${data.error}</div>`;
                }
                updateDashboard();
            });
        }

        function simulateLoad() {
            for(let i = 0; i < 10; i++) {
                setTimeout(() => {
                    const envs = ['dev', 'staging', 'prod'];
                    const actions = ['noop', 'restart', 'scale_up', 'scale_down'];
                    executeAction();
                }, i * 200);
            }
        }

        function updateDashboard() {
            fetch('/api/dashboard-data')
            .then(r => r.json())
            .then(data => {
                // Update metrics
                document.getElementById('total-requests').textContent = data.metrics.total_requests;
                document.getElementById('success-rate').textContent = data.metrics.success_rate + '%';
                document.getElementById('avg-latency').textContent = data.metrics.avg_latency + 'ms';
                
                // Update charts
                updateCharts(data);
                
                // Update logs
                updateLogs(data.logs);
                
                // Update safety alerts
                updateSafetyAlerts(data.safety);
            });
        }

        function updateCharts(data) {
            // Reward chart
            if (charts.reward) {
                charts.reward.data.labels = data.charts.reward.labels;
                charts.reward.data.datasets[0].data = data.charts.reward.data;
                charts.reward.update();
            }
            
            // Action distribution chart
            if (charts.action) {
                charts.action.data.datasets[0].data = data.charts.actions.data;
                charts.action.update();
            }
        }

        function updateLogs(logs) {
            const container = document.getElementById('activity-logs');
            container.innerHTML = logs.map(log => 
                `<div class="log-entry log-${log.level}">[${log.timestamp}] ${log.message}</div>`
            ).join('');
            container.scrollTop = container.scrollHeight;
        }

        function updateSafetyAlerts(safety) {
            const container = document.getElementById('safety-alerts');
            container.innerHTML = safety.violations.map(v => 
                `<div class="alert alert-warning">⚠️ ${v.message} (${v.timestamp})</div>`
            ).join('');
        }

        function initCharts() {
            // Reward trend chart
            const rewardCtx = document.getElementById('rewardChart').getContext('2d');
            charts.reward = new Chart(rewardCtx, {
                type: 'line',
                data: {
                    labels: [],
                    datasets: [{
                        label: 'Reward Score',
                        data: [],
                        borderColor: '#4caf50',
                        backgroundColor: 'rgba(76, 175, 80, 0.1)',
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { labels: { color: '#fff' } } },
                    scales: {
                        x: { ticks: { color: '#fff' }, grid: { color: '#333' } },
                        y: { ticks: { color: '#fff' }, grid: { color: '#333' } }
                    }
                }
            });

            // Action distribution chart
            const actionCtx = document.getElementById('actionChart').getContext('2d');
            charts.action = new Chart(actionCtx, {
                type: 'doughnut',
                data: {
                    labels: ['No-op', 'Restart', 'Scale Up', 'Scale Down'],
                    datasets: [{
                        data: [0, 0, 0, 0],
                        backgroundColor: ['#ff9800', '#4caf50', '#2196f3', '#f44336']
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { labels: { color: '#fff' } } }
                }
            });
        }

        // Initialize dashboard
        initCharts();
        updateDashboard();
        
        // Auto-refresh every 2 seconds
        setInterval(updateDashboard, 2000);
    </script>
</body>
</html>
"""

@app.route('/')
def advanced_dashboard():
    return render_template_string(ADVANCED_DASHBOARD_HTML)

@app.route('/api/execute', methods=['POST'])
def execute_action():
    try:
        spec = request.json
        start_time = datetime.now()
        
        result = rl.process_action_request(spec)
        
        # Calculate reward
        mock_result = {
            'app_id': spec['app_id'],
            'action_type': result['action']['type'],
            'success': True,
            'latency_ms': random.randint(50, 200),
            'partial_recovery': random.choice([True, False])
        }
        reward = rl.record_action_result(mock_result)
        
        # Store metrics
        action_history.append({
            'timestamp': datetime.now(),
            'spec': spec,
            'result': result,
            'reward': reward,
            'success': True
        })
        
        performance_metrics['env_usage'][spec['env']] += 1
        
        return jsonify({
            'success': True, 
            'result': result, 
            'reward': round(reward, 3),
            'latency': mock_result['latency_ms']
        })
        
    except Exception as e:
        action_history.append({
            'timestamp': datetime.now(),
            'spec': spec,
            'error': str(e),
            'success': False
        })
        
        safety_violations.append({
            'timestamp': datetime.now().strftime('%H:%M:%S'),
            'message': str(e),
            'app_id': spec.get('app_id', 'unknown')
        })
        
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/dashboard-data')
def get_dashboard_data():
    # Calculate metrics
    total_requests = len(action_history)
    successful = len([a for a in action_history if a.get('success', False)])
    success_rate = round((successful / max(total_requests, 1)) * 100, 1)
    
    # Recent rewards for chart
    recent_rewards = [a.get('reward', 0) for a in action_history[-20:]]
    reward_labels = [f"T-{20-i}" for i in range(len(recent_rewards))]
    
    # Action distribution
    action_counts = {'noop': 0, 'restart': 0, 'scale_up': 0, 'scale_down': 0}
    for action in action_history:
        if action.get('success') and 'result' in action:
            action_type = action['result']['action']['type']
            if action_type in action_counts:
                action_counts[action_type] += 1
    
    # Recent logs
    logs = []
    for action in action_history[-10:]:
        timestamp = action['timestamp'].strftime('%H:%M:%S')
        if action.get('success'):
            logs.append({
                'timestamp': timestamp,
                'level': 'success',
                'message': f"Action {action['result']['action']['type']} executed for {action['spec']['app_id']}"
            })
        else:
            logs.append({
                'timestamp': timestamp,
                'level': 'error',
                'message': f"Action failed: {action.get('error', 'Unknown error')}"
            })
    
    return jsonify({
        'metrics': {
            'total_requests': total_requests,
            'success_rate': success_rate,
            'avg_latency': random.randint(80, 150)
        },
        'charts': {
            'reward': {
                'labels': reward_labels,
                'data': recent_rewards
            },
            'actions': {
                'data': list(action_counts.values())
            }
        },
        'logs': logs,
        'safety': {
            'violations': safety_violations[-5:]
        }
    })

if __name__ == '__main__':
    print("🚀 Starting Advanced RL Decision Layer Dashboard...")
    print("📊 Open http://localhost:5000 in your browser")
    print("✨ Features: Real-time charts, Analytics, Monitoring, Safety alerts")
    app.run(debug=True, host='0.0.0.0', port=5000)