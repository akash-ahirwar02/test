# 🎯 AI Interview Mock Practice System

Professional AI-powered mock interview platform with **Mistral 7B**, **Redis**, and **Docker**.

## ✨ Features

- ✅ **Dynamic AI Questions** - Generated in real-time, never repeating
- ✅ **Natural Conversations** - Hinglish support, human-like interviewer
- ✅ **Real-time Feedback** - Instant scoring and evaluation
- ✅ **Interview History** - Track your progress over time
- ✅ **Multiple Categories** - Frontend, Backend, DevOps, Data Science, Node.js
- ✅ **Fast Response** - 2-3 seconds per question (optimized)
- ✅ **Self-Hosted** - Complete control, no external API
- ✅ **Production Ready** - Docker, Redis caching, error handling

## 📋 Requirements

### Option A: Docker (Recommended)
- Docker 20.10+
- Docker Compose 2.0+
- 8GB RAM minimum
- 20GB disk space

### Option B: Local Python
- Python 3.9+
- Redis 6.0+
- Ollama installed
- 8GB RAM
- 20GB disk space

## 🚀 Quick Start

### Option 1: Docker Compose (5 minutes)

```bash
# Clone/download project
cd /home/ai_interview

# Make run script executable
chmod +x run.sh

# Start services
./run.sh
# Select option 1 (Docker Compose)
```

Access: `http://localhost:5000`

### Option 2: Local Python

```bash
# Install dependencies
pip install -r backend/requirements.txt

# Start Ollama
ollama serve &

# Start Redis
redis-server &

# Run app
cd backend
python main.py
```

Access: `http://localhost:5000`

## 📁 Project Structure

```
/home/ai_interview/
├── backend/
│   ├── engine.py          # AI engine (dynamic questions)
│   ├── main.py            # Flask app
│   ├── database.py        # Redis wrapper
│   ├── Dockerfile         # Container definition
│   └── requirements.txt    # Dependencies
├── docker-compose.yml     # Docker services
├── run.sh                 # Quick start script
├── .env                   # Configuration
└── README.md             # This file
```

## 🎯 Usage

### Start Interview

1. Open `http://localhost:5000`
2. Select **Role** (Frontend, Backend, etc.)
3. Select **Difficulty** (Beginner, Intermediate, Advanced)
4. Click **Start Interview**

### During Interview

- **Read Question** - Akash asks a technical question
- **Answer** - Type detailed answer (2-3 minutes worth)
- **Get Feedback** - Instant feedback and score (0-10)
- **Next Question** - Continue or end interview
- **View Report** - Get complete analysis

## ⚙️ Configuration

Edit `.env`:

```bash
# Model (mistral = fast, llama3 = powerful)
MODEL_NAME=mistral

# Difficulty
# Beginner - Basic concepts
# Intermediate - 3-5 years experience
# Advanced - 5+ years, expert level

# Categories
# - frontend (React, Vue, JavaScript)
# - backend (Node, Python, Java)
# - devops (Kubernetes, Docker, CI/CD)
# - data-science (ML, AI, Big Data)
# - nodejs (Node.js specific)
```

## 📊 Performance

| Metric | Value |
|--------|-------|
| First Response | 3-5 seconds |
| Follow-up Questions | 2-3 seconds |
| Memory Usage | 4-6 GB |
| Model Size | 4 GB |
| Max Users | 5-10 concurrent |

## 🔧 Troubleshooting

### Slow Response (>5 seconds)

```bash
# Check if model is loaded
docker exec ollama ollama ps

# Check memory usage
docker stats

# Reduce context size in engine.py
# Change num_ctx from 2048 to 1024
```

### Redis Connection Error

```bash
# Check Redis
docker logs redis

# Restart Redis
docker-compose down redis
docker-compose up -d redis
```

### Model Not Loading

```bash
# Check Ollama logs
docker logs ollama

# Manually pull model
docker exec ollama ollama pull mistral
```

### Port 5000 Already in Use

```bash
# Change port in docker-compose.yml
ports:
  - "8000:5000"  # Use 8000 instead

# Or kill process using port 5000
sudo lsof -i :5000
sudo kill -9 <PID>
```

## 📈 Monitoring

### View Logs

```bash
# All services
./run.sh
# Select option 4

# Specific service
docker-compose logs -f interview

# Real-time stats
docker stats
```

### Database Status

```bash
# Check Redis
redis-cli ping
redis-cli KEYS "*"

# Check Ollama models
docker exec ollama ollama list

# Interview sessions
redis-cli GET interview:session_<id>
```

## 🔐 Security Notes

- Runs on `localhost` by default
- No authentication (add Nginx reverse proxy for production)
- Redis accessible only from Docker network
- All data stored locally

For production:
1. Add Nginx reverse proxy with SSL
2. Enable Redis authentication
3. Set up firewall rules
4. Use environment variables for secrets

## 📚 API Endpoints

```
POST /api/start
  - Start new interview
  - Body: {category, difficulty, session_id}

POST /api/answer
  - Submit answer, get feedback
  - Body: {answer, session_id}

POST /api/end
  - End interview, get report
  - Body: {session_id}

GET /api/history
  - Get interview history
  - Params: session_id
```

## 🎓 Supported Categories

### Frontend
- React, Vue, Angular
- HTML, CSS, JavaScript
- Performance optimization
- Testing & debugging

### Backend
- Node.js, Python, Java
- Databases & caching
- APIs & microservices
- Scalability & security

### DevOps
- Kubernetes orchestration
- Docker containerization
- CI/CD pipelines
- Infrastructure & monitoring

### Data Science
- Machine Learning
- Data Engineering
- Neural Networks
- Statistical Analysis

### Node.js
- Express.js
- Async patterns
- Stream processing
- Performance tuning

## 📞 Support

### Common Issues

1. **Model too slow**: Use quantized version
   ```bash
   ollama pull mistral:q4_0  # 4-bit quantized
   ```

2. **High memory usage**: Reduce num_ctx or use smaller model

3. **Redis errors**: Ensure port 6379 is free

4. **Connection timeouts**: Wait 2-3 minutes for model to load first time

## 🚀 Production Deployment

### On VPS/Server

```bash
# Clone repository
git clone <repo> /home/ai_interview
cd /home/ai_interview

# Setup environment
cp .env.example .env
# Edit .env with production values

# Start with systemd
sudo cp deployment/interview.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable interview
sudo systemctl start interview

# Setup Nginx reverse proxy
sudo cp deployment/nginx.conf /etc/nginx/sites-available/interview
sudo systemctl restart nginx
```

### Docker Swarm

```bash
docker swarm init
docker stack deploy -c docker-compose.yml interview
```

### Kubernetes

```bash
kubectl apply -f deployment/k8s/
```

## 🎉 Getting Started

1. **Install Docker & Compose**
   ```bash
   # Ubuntu
   sudo apt install docker.io docker-compose
   ```

2. **Clone Project**
   ```bash
   git clone <repo> /home/ai_interview
   cd /home/ai_interview
   ```

3. **Start System**
   ```bash
   chmod +x run.sh
   ./run.sh
   # Select option 1
   ```

4. **Wait for Services**
   - Ollama: 2-3 minutes first run (downloading model)
   - Redis: 30 seconds
   - App: Ready immediately

5. **Access**
   - Open browser: http://localhost:5000
   - Start practicing! 🎯

## 📊 Monitoring Dashboard

Check health:
```bash
./run.sh
# Select option 6 (Health Check)
```

Outputs:
- ✅ Ollama running
- ✅ Redis running
- ✅ Interview app running

## 🔄 Updates

```bash
# Update code
git pull

# Rebuild containers
docker-compose build --no-cache

# Restart
docker-compose down
docker-compose up -d
```

## 📝 Configuration Details

### Model Parameters

```python
temperature=0.8      # Higher = more creative
top_p=0.95          # Nucleus sampling
top_k=40            # Token diversity
num_ctx=2048        # Context window
```

Adjust in `engine.py` for different behavior.

### Interview Difficulty

- **Beginner**: Basic concepts, easy questions
- **Intermediate**: 3-5 years experience level
- **Advanced**: 5+ years, complex scenarios

### Categories

Custom question contexts for each role - see `QUESTION_CONTEXTS` in `engine.py`.

## 💡 Tips

1. **For Fresh Start**: `docker-compose down -v` (removes volumes)
2. **Speed Up**: First interview will be slow (model loading)
3. **Better Answers**: Practice with 5-10 questions before real interviews
4. **Difficulty**: Start easy, progress to harder levels
5. **Feedback**: Read feedback carefully, apply learnings

## 📜 License

MIT

## 🤝 Contributing

Issues & PRs welcome!

---

**Happy Interviewing! 🚀**

Questions? Check logs: `docker-compose logs -f`

Need help? Run health check: `./run.sh` → Option 6
