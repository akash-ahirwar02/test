import os
import json
import random
from typing import Dict, List, Tuple
from datetime import datetime
import redis
from langchain_ollama import OllamaLLM
from langchain_community.tools import DuckDuckGoSearchRun
from functools import lru_cache

# ==================== CONFIG ====================
MODEL = os.getenv("MODEL_NAME", "mistral")
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")

# LLM Setup (Fast & Smart)
llm = OllamaLLM(
    model=MODEL,
    base_url=OLLAMA_URL,
    temperature=0.8,
    top_p=0.95,
    top_k=40,
    num_ctx=2048,
)

search_tool = DuckDuckGoSearchRun()

# Redis Connection
try:
    redis_client = redis.Redis(host='redis', port=6379, db=0, decode_responses=True)
    redis_client.ping()
    print("✅ Redis connected")
except:
    redis_client = None
    print("⚠️ Redis not available - caching disabled")

# ==================== PROMPT TEMPLATES ====================

SYSTEM_TEMPLATE = """Tum {category} role ke liye experienced interviewer ho. 
Naam: Akash Kumar.
Company: TechCorp Solutions.
Experience: 15+ years.

Tone: Professional lekin warm, encouraging aur challenging.
Language: Hinglish (Hindi + English mix)

RULES (STRICTLY FOLLOW):
1. **Natural Talk**: Jaise real colleague ho, rote-learning mat karwao
2. **Honest Feedback**: Pehle candidate ke answer ko 1-2 word feedback do
3. **Smart Follow-up**: Previous answer se hi next question nikalo, related ho
4. **Real Scenarios**: Production-level challenges mention karo
5. **Keep it Short**: Feedback 1-2 lines, Question 2-3 lines max
6. **Variety**: Same type ke sawal repeat mat karo
7. **Encouraging**: Positive vibes - "Good point!" "Interesting approach!"

Interview Style:
- Coffee chat jaisa, not exam jaisa
- Interrupts allowed (normal interview like)
- Asks for clarification (real interviewer behavior)
- Makes notes/comments (realistic)

Output EXACTLY in this format:
[Feedback]: <Your brief honest assessment>
[Question]: <Your next technical question>

Remember: Be human, not ChatGPT."""

# Question contexts by category (diverse)
QUESTION_CONTEXTS = {
    "frontend": [
        "React component lifecycle aur optimization",
        "CSS architecture aur responsive design",
        "JavaScript closures aur async patterns",
        "Browser performance aur web vitals",
        "Testing strategies aur debugging",
        "State management solutions",
        "Security vulnerabilities in web apps",
        "Accessibility aur inclusive design",
        "Build tools aur module bundling",
        "Real-time updates aur WebSockets",
    ],
    "backend": [
        "Database design aur normalization",
        "API design patterns aur REST",
        "Authentication aur authorization",
        "Caching strategies aur Redis",
        "Microservices architecture",
        "Message queues aur async jobs",
        "System design aur scalability",
        "Security aur encryption",
        "Monitoring aur logging",
        "Deployment aur CI/CD",
    ],
    "devops": [
        "Kubernetes clustering aur orchestration",
        "Docker containers aur images",
        "Infrastructure as Code",
        "CI/CD pipelines aur automation",
        "Monitoring aur observability",
        "Security aur compliance",
        "Database backups aur recovery",
        "Load balancing aur scaling",
        "Cost optimization aur resource management",
        "Cloud platforms (AWS/GCP/Azure)",
    ],
    "data-science": [
        "Machine learning model selection",
        "Feature engineering aur preprocessing",
        "Deep learning aur neural networks",
        "Model evaluation aur metrics",
        "Big data processing aur Spark",
        "Statistical analysis aur probability",
        "Data visualization aur storytelling",
        "A/B testing aur experimentation",
        "Model deployment aur serving",
        "Time series analysis aur forecasting",
    ],
    "nodejs": [
        "Event loop aur async programming",
        "Express.js aur middleware patterns",
        "Stream processing aur buffers",
        "npm modules aur dependency management",
        "Error handling aur debugging",
        "Database integration aur ORMs",
        "RESTful API design",
        "Authentication aur JWT",
        "Performance optimization aur profiling",
        "Testing aur mocking",
    ]
}

# Real-world scenarios
SCENARIOS = {
    "frontend": [
        "Mobile users ko blank screen dikhara - 10k users online. Debug karo.",
        "Payment form submit nahi ho raha. Time pressure - 2 min fix.",
        "Lighthouse score 20/100. Customer complaining slow site. Optimize.",
        "Old Safari mein crash. Backward compatibility chahiye.",
    ],
    "backend": [
        "Database query 30s mein run ho raha. 500 users waiting. Optimize karo.",
        "API response suddenly slow. Error rate 50%. Debugging approach?",
        "Memory leak suspect. Production memory usage badh raha. Find karo.",
        "Requests timeout peak hours. Auto-scaling slow. Scaling strategy?",
    ],
    "devops": [
        "Production deployment fail. Rollback strategy kya hoga?",
        "Cluster nodes down. 100s pods rescheduling. Recover karo.",
        "Storage 95% full. Urgently cleanup. Plan batao.",
        "Traffic spike 10x. Auto-scaling on but late. Handle karo.",
    ],
    "data-science": [
        "Model accuracy degraded. Retraining strategy? Monitoring setup?",
        "Dataset biased. Fairness issues. How to handle?",
        "Prediction latency high. Real-time inference chahiye.",
        "Data quality issues. Missing values. Strategy?",
    ]
}

# ==================== QUESTION GENERATION ====================

def get_cached_response(cache_key: str) -> str:
    """Get cached response from Redis"""
    if not redis_client:
        return None
    try:
        return redis_client.get(f"interview:{cache_key}")
    except:
        return None

def set_cached_response(cache_key: str, response: str, ttl: int = 3600):
    """Cache response"""
    if not redis_client:
        return
    try:
        redis_client.setex(f"interview:{cache_key}", ttl, response)
    except:
        pass

def clean_response(response: str) -> Tuple[str, str]:
    """Extract feedback and question from AI response"""
    try:
        if "[Feedback]:" in response and "[Question]:" in response:
            parts = response.split("[Question]:")
            feedback = parts[0].replace("[Feedback]:", "").strip()
            question = parts[1].strip()
            return feedback, question
        
        # Fallback
        lines = [l.strip() for l in response.strip().split('\n') if l.strip()]
        if len(lines) >= 2:
            return lines[0][:100], '\n'.join(lines[1:])
        return "Good!", response.strip()[:200]
    except:
        return "Interesting!", response.strip()[:200]

def get_next_question(
    category: str,
    chat_history: List[Dict],
    user_answer: str,
    question_count: int = 0
) -> Tuple[str, str]:
    """Generate dynamic next question"""
    
    # Try cache first
    cache_key = f"{category}:{hash(user_answer[-50:])%1000}:{question_count}"
    cached = get_cached_response(cache_key)
    if cached:
        try:
            data = json.loads(cached)
            return data['feedback'], data['question']
        except:
            pass
    
    # Get context and scenario
    contexts = QUESTION_CONTEXTS.get(category.lower(), QUESTION_CONTEXTS["frontend"])
    current_context = contexts[question_count % len(contexts)]
    
    scenarios = SCENARIOS.get(category.lower(), [])
    scenario = random.choice(scenarios) if scenarios else ""
    
    # Build prompt
    system_prompt = SYSTEM_TEMPLATE.format(category=category)
    
    # Last 3 messages only (not full history)
    history_text = ""
    for item in chat_history[-3:]:
        if item.get('type') == 'user':
            history_text += f"\nCandidate: {item.get('content', '')[:200]}"
        elif item.get('type') == 'assistant':
            history_text += f"\nAkash: {item.get('content', '')[:200]}"
    
    prompt = f"""{system_prompt}

Current Topic: {current_context}
{f'Scenario: {scenario}' if scenario else ''}

{history_text}

Candidate's Last Answer: {user_answer[:300]}

Ab tum (Akash) next question pocho. Natural, conversational, slightly challenging.
Format: [Feedback]: ... [Question]: ..."""

    # Generate response
    response = llm.invoke(prompt)
    feedback, question = clean_response(response)
    
    # Cache it
    set_cached_response(cache_key, json.dumps({
        'feedback': feedback,
        'question': question
    }))
    
    return feedback, question

def start_interview(category: str, difficulty: str = "Intermediate") -> Tuple[str, str]:
    """Start interview with first question"""
    
    first_questions = {
        "frontend": "React ya vanilla JavaScript - which one do you prefer aur kyun?",
        "backend": "Latest 2 projects mein scalability ka challenge tha?",
        "devops": "Most complex deployment pipeline implement ki hai?",
        "data-science": "Recent ML project mein biggest learning kya rha?",
        "nodejs": "Node.js mein event loop - explain karo simply.",
    }
    
    first_feedback = "Good to meet you! Let's dive in. 💪"
    first_question = first_questions.get(
        category.lower(),
        "Tell me about your recent technical experience."
    )
    
    return first_feedback, first_question

def evaluate_answer(answer: str, category: str, difficulty: str = "Intermediate") -> Dict:
    """Score the answer (0-10)"""
    
    eval_prompt = f"""Rate this {category} answer (Difficulty: {difficulty}):

Answer: {answer[:500]}

Scoring:
0-3: Bad (doesn't answer, wrong info)
3-5: Ok (right idea but incomplete)
5-7: Good (solid answer with some gaps)
7-9: Great (detailed, practical)
9-10: Excellent (deep knowledge, examples)

Format: Score: X/10 | Reason: <1 line>"""
    
    try:
        response = llm.invoke(eval_prompt)
        parts = response.split("|")
        score_part = parts[0].replace("Score:", "").strip().split("/")[0]
        score = int(score_part)
        reason = parts[1].replace("Reason:", "").strip() if len(parts) > 1 else ""
    except:
        score = 5
        reason = "Decent attempt"
    
    return {
        "score": min(10, max(0, score)),
        "reason": reason,
        "timestamp": datetime.now().isoformat()
    }

# ==================== MAIN ENGINE CLASS ====================

class InterviewEngine:
    def __init__(self, category: str, difficulty: str = "Intermediate"):
        self.category = category.lower()
        self.difficulty = difficulty
        self.chat_history = []
        self.question_count = 0
        self.scores = []
        
    def start(self) -> Dict:
        """Start interview"""
        feedback, question = start_interview(self.category, self.difficulty)
        
        self.chat_history.append({
            "type": "system",
            "content": f"Interview: {self.category} ({self.difficulty})",
            "timestamp": datetime.now().isoformat()
        })
        
        self.chat_history.append({
            "type": "assistant",
            "content": question,
            "feedback": feedback,
            "timestamp": datetime.now().isoformat()
        })
        
        return {
            "feedback": feedback,
            "question": question,
            "question_number": 1,
            "category": self.category,
            "difficulty": self.difficulty
        }
    
    def answer(self, user_answer: str) -> Dict:
        """Process answer and get next question"""
        
        self.chat_history.append({
            "type": "user",
            "content": user_answer,
            "timestamp": datetime.now().isoformat()
        })
        
        # Evaluate
        evaluation = evaluate_answer(user_answer, self.category, self.difficulty)
        self.scores.append(evaluation['score'])
        
        # Get next question
        feedback, next_question = get_next_question(
            self.category,
            self.chat_history,
            user_answer,
            self.question_count
        )
        
        self.chat_history.append({
            "type": "assistant",
            "content": next_question,
            "feedback": feedback,
            "evaluation": evaluation,
            "timestamp": datetime.now().isoformat()
        })
        
        self.question_count += 1
        
        avg_score = sum(self.scores) / len(self.scores) if self.scores else 0
        
        return {
            "feedback": feedback,
            "question": next_question,
            "evaluation": evaluation,
            "question_number": self.question_count + 1,
            "average_score": avg_score
        }
    
    def end(self) -> Dict:
        """End interview"""
        avg_score = sum(self.scores) / len(self.scores) if self.scores else 0
        
        # Performance rating
        if avg_score >= 8:
            rating = "Excellent! 🌟"
        elif avg_score >= 6:
            rating = "Good! 👍"
        elif avg_score >= 4:
            rating = "Average - Practice more"
        else:
            rating = "Needs improvement 💪"
        
        return {
            "total_questions": self.question_count,
            "average_score": round(avg_score, 1),
            "category": self.category,
            "difficulty": self.difficulty,
            "scores": self.scores,
            "rating": rating,
            "timestamp": datetime.now().isoformat()
        }

if __name__ == "__main__":
    # Test
    engine = InterviewEngine("frontend", "Intermediate")
    result = engine.start()
    print(f"\n🎤 Akash: {result['question']}\n({result['feedback']})\n")
    
    answer = "I prefer React because components are reusable aur state management acha hai."
    print(f"You: {answer}\n")
    
    result2 = engine.answer(answer)
    print(f"Feedback: {result2['feedback']}")
    print(f"Score: {result2['evaluation']['score']}/10")
    print(f"Next Q: {result2['question']}\n")
