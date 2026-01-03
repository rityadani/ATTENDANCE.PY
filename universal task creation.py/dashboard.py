# dashboard.py - Simple web dashboard for RL Decision Layer

from flask import Flask, render_template_string, jsonify, request
from rl_decision_layer import RLDecisionLayer
import json
from datetime import datetime

app = Flask(__name__)
rl = RLDecisionLayer()

# Store recent actions for display
recent_actions = []

DASHBOARD_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>RL Decision Layer Dashboard</title>
    <style>
        body { font-family: Arial; margin: 20px; background: #f5f5f5; }
        .container { max-width: 1200px; margin: 0 auto; }
        .card { background: white; padding: 20px; margin: 10px 0; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .status { padding: 10px; border-radius: 4px; margin: 5px 0; }
        .success { background: #d4edda; color: #155724; }
        .warning { background: #fff3cd; color: #856404; }
        .error { background: #f8d7da; color: #721c24; }
        button { background: #007bff; color: white; padding: 10px 20px; border: none; border-radius: 4px; cursor: pointer; }
        input, select { padding: 8px; margin: 5px; border: 1px solid #ddd; border-radius: 4px; }
        .metrics { display: flex; gap: 20px; }
        .metric { text-align: center; }
    </style>
</head>
<body>
    <div class="container">
        <h1>🤖 RL Decision Layer Dashboard</h1>
        
        <div class="card">
            <h3>System Metrics</h3>
            <div class="metrics">
                <div class="metric">
                    <h4 id="total-actions">0</h4>
                    <p>Total Actions</p>
                </div>
                <div class="metric">
                    <h4 id="safety-blocks">0</h4>
                    <p>Safety Blocks</p>
                </div>
                <div class="metric">
                    <h4 id="avg-reward">0.0</h4>
                    <p>Avg Reward</p>
                </div>
            </div>
        </div>

        <div class="card">
            <h3>Test Action</h3>
            <div>
                <input type="text" id="app-id" placeholder="App ID" value="test-app">
                <select id="env">
                    <option value="dev">Dev</option>
                    <option value="staging">Staging</option>
                    <option value="prod">Prod</option>
                </select>
                <select id="action-type">
                    <option value="noop">No-op</option>
                    <option value="restart">Restart</option>
                    <option value="scale_up">Scale Up</option>
                    <option value="scale_down">Scale Down</option>
                </select>
                <button onclick="testAction()">Execute Action</button>
            </div>
            <div id="action-result"></div>
        </div>

        <div class="card">
            <h3>Recent Actions</h3>
            <div id="recent-actions"></div>
        </div>
    </div>

    <script>
        function testAction() {
            const spec = {
                app_id: document.getElementById('app-id').value,
                env: document.getElementById('env').value,
                action: {type: document.getElementById('action-type').value}
            };
            
            fetch('/api/action', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(spec)
            })
            .then(r => r.json())
            .then(data => {
                const result = document.getElementById('action-result');
                if (data.success) {
                    result.innerHTML = `<div class="status success">✅ Action: ${data.result.action.type}</div>`;
                } else {
                    result.innerHTML = `<div class="status error">❌ ${data.error}</div>`;
                }
                loadRecentActions();
                loadMetrics();
            });
        }

        function loadRecentActions() {
            fetch('/api/recent')
            .then(r => r.json())
            .then(data => {
                const container = document.getElementById('recent-actions');
                container.innerHTML = data.map(action => 
                    `<div class="status ${action.status}">${action.timestamp} - ${action.app_id} (${action.env}): ${action.action_type} ${action.result}</div>`
                ).join('');
            });
        }

        function loadMetrics() {
            fetch('/api/metrics')
            .then(r => r.json())
            .then(data => {
                document.getElementById('total-actions').textContent = data.total_actions;
                document.getElementById('safety-blocks').textContent = data.safety_blocks;
                document.getElementById('avg-reward').textContent = data.avg_reward.toFixed(2);
            });
        }

        // Load data on page load
        loadRecentActions();
        loadMetrics();
        
        // Auto refresh every 5 seconds
        setInterval(() => {
            loadRecentActions();
            loadMetrics();
        }, 5000);
    </script>
</body>
</html>
"""

@app.route('/')
def dashboard():
    return render_template_string(DASHBOARD_HTML)

@app.route('/api/action', methods=['POST'])
def process_action():
    try:
        spec = request.json
        result = rl.process_action_request(spec)
        
        # Log action
        recent_actions.append({
            'timestamp': datetime.now().strftime('%H:%M:%S'),
            'app_id': spec['app_id'],
            'env': spec['env'],
            'action_type': result['action']['type'],
            'result': '✅ Success',
            'status': 'success'
        })
        
        return jsonify({'success': True, 'result': result})
    except Exception as e:
        recent_actions.append({
            'timestamp': datetime.now().strftime('%H:%M:%S'),
            'app_id': spec.get('app_id', 'unknown'),
            'env': spec.get('env', 'unknown'),
            'action_type': spec.get('action', {}).get('type', 'unknown'),
            'result': f'❌ {str(e)}',
            'status': 'error'
        })
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/recent')
def get_recent():
    return jsonify(recent_actions[-10:])  # Last 10 actions

@app.route('/api/metrics')
def get_metrics():
    total = len(recent_actions)
    blocks = len([a for a in recent_actions if 'Safety violation' in a['result']])
    
    return jsonify({
        'total_actions': total,
        'safety_blocks': blocks,
        'avg_reward': 0.75  # Mock value
    })

if __name__ == '__main__':
    print("🚀 Starting RL Decision Layer Dashboard...")
    print("📊 Open http://localhost:5000 in your browser")
    app.run(debug=True, host='0.0.0.0', port=5000)