import os
import json
from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import redis
from datetime import datetime
from engine import InterviewEngine

# ==================== SETUP ====================

app = Flask(__name__)
CORS(app)

# Redis for session management
try:
    redis_client = redis.Redis(host='redis', port=6379, db=0, decode_responses=True)
    redis_client.ping()
except:
    redis_client = None
    print("⚠️ Redis not available")

# Interview sessions in memory
interview_sessions = {}

# ==================== ROUTES ====================

@app.route('/')
def home():
    """Home page with UI"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/start', methods=['POST'])
def start_interview():
    """Start new interview"""
    try:
        data = request.json
        session_id = data.get('session_id')
        category = data.get('category', 'frontend').lower()
        difficulty = data.get('difficulty', 'Intermediate')
        
        # Validate
        valid_categories = ['frontend', 'backend', 'devops', 'data-science', 'nodejs']
        if category not in valid_categories:
            category = 'frontend'
        
        # Create engine
        engine = InterviewEngine(category, difficulty)
        interview_sessions[session_id] = engine
        
        # Start
        result = engine.start()
        
        # Cache to Redis
        if redis_client:
            redis_client.setex(
                f"interview:{session_id}",
                86400,
                json.dumps(engine.chat_history, default=str)
            )
        
        return jsonify({
            "success": True,
            "feedback": result['feedback'],
            "question": result['question'],
            "question_number": result['question_number'],
            "category": result['category'],
            "difficulty": result['difficulty']
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/answer', methods=['POST'])
def submit_answer():
    """Submit answer and get next question"""
    try:
        data = request.json
        session_id = data.get('session_id')
        user_answer = data.get('answer', '').strip()
        
        if not user_answer:
            return jsonify({"error": "Answer required"}), 400
        
        # Get engine
        if session_id not in interview_sessions:
            return jsonify({"error": "Session not found"}), 404
        
        engine = interview_sessions[session_id]
        
        # Process answer
        result = engine.answer(user_answer)
        
        # Cache
        if redis_client:
            redis_client.setex(
                f"interview:{session_id}",
                86400,
                json.dumps(engine.chat_history, default=str)
            )
        
        return jsonify({
            "success": True,
            "feedback": result['feedback'],
            "evaluation": result['evaluation'],
            "question": result['question'],
            "question_number": result['question_number'],
            "average_score": round(result['average_score'], 1)
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/end', methods=['POST'])
def end_interview():
    """End interview and get report"""
    try:
        data = request.json
        session_id = data.get('session_id')
        
        if session_id not in interview_sessions:
            return jsonify({"error": "Session not found"}), 404
        
        engine = interview_sessions[session_id]
        report = engine.end()
        
        # Cleanup
        del interview_sessions[session_id]
        if redis_client:
            redis_client.delete(f"interview:{session_id}")
        
        return jsonify({
            "success": True,
            "report": report
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/history', methods=['GET'])
def get_history():
    """Get interview history"""
    try:
        session_id = request.args.get('session_id')
        
        if not session_id:
            return jsonify({"error": "session_id required"}), 400
        
        # From memory
        if session_id in interview_sessions:
            history = interview_sessions[session_id].chat_history
        # From Redis
        elif redis_client:
            data = redis_client.get(f"interview:{session_id}")
            history = json.loads(data) if data else []
        else:
            return jsonify({"error": "Session not found"}), 404
        
        return jsonify({
            "success": True,
            "history": history
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# ==================== HTML TEMPLATE ====================

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>🎯 AI Interview - Akash</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1000px;
            margin: 0 auto;
            background: white;
            border-radius: 15px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            padding: 40px;
        }
        
        h1 {
            color: #667eea;
            margin-bottom: 5px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .subtitle {
            color: #999;
            margin-bottom: 30px;
            font-size: 14px;
        }
        
        .form-group {
            margin-bottom: 20px;
        }
        
        label {
            display: block;
            font-weight: 600;
            margin-bottom: 8px;
            color: #333;
        }
        
        input, select, textarea {
            width: 100%;
            padding: 12px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 16px;
            font-family: inherit;
            transition: all 0.3s;
        }
        
        input:focus, select:focus, textarea:focus {
            outline: none;
            border-color: #667eea;
            box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
        }
        
        textarea {
            min-height: 100px;
            resize: vertical;
        }
        
        button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 12px 30px;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s;
            width: 100%;
            margin-top: 10px;
        }
        
        button:hover:not(:disabled) {
            transform: translateY(-2px);
            box-shadow: 0 10px 20px rgba(102, 126, 234, 0.3);
        }
        
        button:disabled {
            background: #ccc;
            cursor: not-allowed;
        }
        
        .question-box {
            background: linear-gradient(135deg, #f8f9ff 0%, #f0f7ff 100%);
            padding: 25px;
            border-radius: 10px;
            margin-bottom: 20px;
            border-left: 5px solid #667eea;
            min-height: 100px;
        }
        
        .interviewer-name {
            font-weight: 600;
            color: #667eea;
            font-size: 13px;
            margin-bottom: 8px;
            text-transform: uppercase;
        }
        
        .question-text {
            font-size: 18px;
            font-weight: 500;
            color: #333;
            line-height: 1.6;
        }
        
        .feedback-box {
            background: #fff3cd;
            padding: 15px;
            border-radius: 8px;
            border-left: 4px solid #ffc107;
            margin-bottom: 15px;
            display: none;
        }
        
        .feedback-box.show {
            display: block;
        }
        
        .score-box {
            background: #d4edda;
            padding: 15px;
            border-radius: 8px;
            border-left: 4px solid #28a745;
            margin-bottom: 15px;
            display: none;
        }
        
        .score-box.show {
            display: block;
        }
        
        .score-value {
            font-size: 24px;
            font-weight: 700;
            color: #28a745;
        }
        
        .loading {
            display: none;
            text-align: center;
            padding: 20px;
        }
        
        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #667eea;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto 10px;
        }
        
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        
        .progress-bar {
            width: 100%;
            height: 8px;
            background: #e0e0e0;
            border-radius: 4px;
            margin-bottom: 20px;
            overflow: hidden;
        }
        
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            transition: width 0.3s;
        }
        
        .step-info {
            font-weight: 600;
            color: #667eea;
            margin-bottom: 15px;
            font-size: 14px;
        }
        
        .setup-screen, .interview-screen, .report-screen {
            display: none;
        }
        
        .setup-screen.active, .interview-screen.active, .report-screen.active {
            display: block;
            animation: fadeIn 0.3s ease-in;
        }
        
        @keyframes fadeIn {
            from { opacity: 0; }
            to { opacity: 1; }
        }
        
        .button-group {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            margin-top: 15px;
        }
        
        .report-item {
            background: #f9f9f9;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #667eea;
            margin-bottom: 15px;
        }
        
        .badge {
            display: inline-block;
            background: #667eea;
            color: white;
            padding: 6px 12px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: 600;
            margin-top: 10px;
            margin-right: 8px;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>🎯 AI Interview Practice</h1>
        <p class="subtitle">Interview with Akash - Senior Tech Interviewer</p>
        
        <!-- Setup -->
        <div class="setup-screen active">
            <div class="form-group">
                <label>📌 Role:</label>
                <select id="category">
                    <option value="frontend">Frontend Developer</option>
                    <option value="backend">Backend Developer</option>
                    <option value="devops">DevOps Engineer</option>
                    <option value="data-science">Data Scientist</option>
                    <option value="nodejs">Node.js Developer</option>
                </select>
            </div>
            
            <div class="form-group">
                <label>📊 Difficulty:</label>
                <select id="difficulty">
                    <option value="Beginner">Beginner</option>
                    <option value="Intermediate" selected>Intermediate</option>
                    <option value="Advanced">Advanced</option>
                </select>
            </div>
            
            <button onclick="startInterview()">Start Interview 🚀</button>
        </div>
        
        <!-- Interview -->
        <div class="interview-screen">
            <div class="progress-bar">
                <div class="progress-fill" id="progress"></div>
            </div>
            
            <div class="step-info">
                Q<span id="q-num">1</span> | <span id="cat-name">Frontend</span> | <span id="level-name">Intermediate</span>
            </div>
            
            <div class="question-box">
                <div class="interviewer-name">🎤 Akash Kumar</div>
                <div class="question-text" id="question">Loading...</div>
            </div>
            
            <div class="feedback-box" id="feedback-box">
                <div style="font-weight: 600; color: #856404; margin-bottom: 5px;">💡 Feedback:</div>
                <div style="color: #856404;" id="feedback-text"></div>
            </div>
            
            <div class="score-box" id="score-box">
                <div style="color: #155724;">Score:</div>
                <div class="score-value" id="score-val"></div>
                <div style="color: #155724; font-size: 14px;" id="score-reason"></div>
            </div>
            
            <div class="form-group">
                <label>💬 Your Answer:</label>
                <textarea id="answer" placeholder="Detailed answer likho..."></textarea>
            </div>
            
            <button onclick="submitAnswer()" id="submit-btn">Submit ✅</button>
            
            <div class="loading" id="loading">
                <div class="spinner"></div>
                <p>Akash thinking... (2-3 seconds)</p>
            </div>
            
            <div class="button-group" id="next-btns" style="display: none;">
                <button onclick="nextQuestion()">Next ➡️</button>
                <button onclick="endInterview()" style="background: #4CAF50;">End 🏁</button>
            </div>
        </div>
        
        <!-- Report -->
        <div class="report-screen">
            <h2>📊 Interview Report</h2>
            <div id="report-content" style="margin-top: 20px;"></div>
            <button onclick="location.reload()" style="margin-top: 20px;">New Interview 🔄</button>
        </div>
    </div>
    
    <script>
        let sessionId = 'session_' + Date.now();
        let qNum = 0;
        let totalQ = 5;
        let cat = 'frontend';
        let level = 'Intermediate';
        
        async function startInterview() {
            cat = document.getElementById('category').value;
            level = document.getElementById('difficulty').value;
            
            const res = await fetch('/api/start', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    session_id: sessionId,
                    category: cat,
                    difficulty: level
                })
            });
            
            const data = await res.json();
            
            if (data.success) {
                qNum = 1;
                document.querySelector('.setup-screen').classList.remove('active');
                document.querySelector('.interview-screen').classList.add('active');
                
                document.getElementById('cat-name').innerText = cat;
                document.getElementById('level-name').innerText = level;
                document.getElementById('question').innerText = data.question;
                updateProgress();
            }
        }
        
        async function submitAnswer() {
            const ans = document.getElementById('answer').value.trim();
            
            if (!ans) {
                alert('Answer likho!');
                return;
            }
            
            document.getElementById('submit-btn').disabled = true;
            document.getElementById('loading').style.display = 'block';
            
            try {
                const res = await fetch('/api/answer', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({
                        session_id: sessionId,
                        answer: ans
                    })
                });
                
                const data = await res.json();
                
                if (data.success) {
                    // Show feedback
                    document.getElementById('feedback-text').innerText = data.feedback;
                    document.getElementById('feedback-box').classList.add('show');
                    
                    // Show score
                    document.getElementById('score-val').innerText = data.evaluation.score + '/10';
                    document.getElementById('score-reason').innerText = data.evaluation.reason;
                    document.getElementById('score-box').classList.add('show');
                    
                    // Show next buttons
                    document.getElementById('next-btns').style.display = 'grid';
                    document.getElementById('submit-btn').style.display = 'none';
                    
                    // Update avg
                    if (data.average_score) {
                        document.getElementById('cat-name').innerText = 
                            `${cat} (Avg: ${data.average_score})`;
                    }
                }
            } finally {
                document.getElementById('loading').style.display = 'none';
                document.getElementById('submit-btn').disabled = false;
            }
        }
        
        async function nextQuestion() {
            qNum++;
            
            if (qNum > totalQ) {
                endInterview();
                return;
            }
            
            document.getElementById('answer').value = '';
            document.getElementById('feedback-box').classList.remove('show');
            document.getElementById('score-box').classList.remove('show');
            document.getElementById('next-btns').style.display = 'none';
            document.getElementById('submit-btn').style.display = 'block';
            document.getElementById('q-num').innerText = qNum;
            document.getElementById('question').innerText = 'Loading...';
            
            updateProgress();
        }
        
        async function endInterview() {
            const res = await fetch('/api/end', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ session_id: sessionId })
            });
            
            const data = await res.json();
            
            if (data.success) {
                const r = data.report;
                let html = `
                    <div class="report-item">
                        <p><strong>Category:</strong> ${r.category}</p>
                        <p><strong>Difficulty:</strong> ${r.difficulty}</p>
                        <p><strong>Questions:</strong> ${r.total_questions}</p>
                        <p><strong>Average Score:</strong> ${r.average_score}/10</p>
                        <p><strong>Rating:</strong> ${r.rating}</p>
                        <p><strong>Scores:</strong> ${r.scores.join(', ')}</p>
                    </div>
                `;
                
                document.getElementById('report-content').innerHTML = html;
                document.querySelector('.interview-screen').classList.remove('active');
                document.querySelector('.report-screen').classList.add('active');
            }
        }
        
        function updateProgress() {
            const p = (qNum / totalQ) * 100;
            document.getElementById('progress').style.width = p + '%';
        }
    </script>
</body>
</html>
'''

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
