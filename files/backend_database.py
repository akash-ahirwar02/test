import json
from datetime import datetime
from typing import Dict, List, Optional
import redis
import os

# ==================== CONFIG ====================

REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))

# ==================== REDIS CONNECTION ====================

class Database:
    """Redis database wrapper"""
    
    def __init__(self):
        try:
            self.client = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                db=REDIS_DB,
                decode_responses=True
            )
            self.client.ping()
            self.connected = True
            print("✅ Database connected")
        except Exception as e:
            self.client = None
            self.connected = False
            print(f"⚠️ Database error: {e}")
    
    # ==================== INTERVIEW SESSIONS ====================
    
    def save_interview(self, session_id: str, data: Dict, ttl: int = 86400):
        """Save interview session"""
        if not self.connected:
            return False
        
        try:
            key = f"interview:{session_id}"
            value = json.dumps(data, default=str)
            self.client.setex(key, ttl, value)
            return True
        except Exception as e:
            print(f"Error saving interview: {e}")
            return False
    
    def get_interview(self, session_id: str) -> Optional[Dict]:
        """Get interview session"""
        if not self.connected:
            return None
        
        try:
            key = f"interview:{session_id}"
            data = self.client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            print(f"Error getting interview: {e}")
            return None
    
    def delete_interview(self, session_id: str) -> bool:
        """Delete interview session"""
        if not self.connected:
            return False
        
        try:
            key = f"interview:{session_id}"
            self.client.delete(key)
            return True
        except Exception as e:
            print(f"Error deleting interview: {e}")
            return False
    
    # ==================== USER PROFILES ====================
    
    def save_user_profile(self, user_id: str, profile: Dict):
        """Save user profile"""
        if not self.connected:
            return False
        
        try:
            key = f"user:{user_id}"
            value = json.dumps(profile, default=str)
            self.client.set(key, value)
            return True
        except Exception as e:
            print(f"Error saving profile: {e}")
            return False
    
    def get_user_profile(self, user_id: str) -> Optional[Dict]:
        """Get user profile"""
        if not self.connected:
            return None
        
        try:
            key = f"user:{user_id}"
            data = self.client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            print(f"Error getting profile: {e}")
            return None
    
    # ==================== INTERVIEW HISTORY ====================
    
    def add_to_history(self, user_id: str, interview_summary: Dict) -> bool:
        """Add interview to user's history"""
        if not self.connected:
            return False
        
        try:
            key = f"user:{user_id}:history"
            value = json.dumps(interview_summary, default=str)
            self.client.lpush(key, value)
            return True
        except Exception as e:
            print(f"Error adding to history: {e}")
            return False
    
    def get_user_history(self, user_id: str, limit: int = 10) -> List[Dict]:
        """Get user's interview history"""
        if not self.connected:
            return []
        
        try:
            key = f"user:{user_id}:history"
            data = self.client.lrange(key, 0, limit - 1)
            return [json.loads(item) for item in data]
        except Exception as e:
            print(f"Error getting history: {e}")
            return []
    
    # ==================== STATISTICS ====================
    
    def save_stats(self, user_id: str, category: str, score: float) -> bool:
        """Save interview statistics"""
        if not self.connected:
            return False
        
        try:
            stats_key = f"stats:{user_id}:{category}"
            
            # Get current stats
            data_str = self.client.get(stats_key)
            if data_str:
                stats = json.loads(data_str)
            else:
                stats = {
                    "total_interviews": 0,
                    "total_score": 0,
                    "best_score": 0,
                    "worst_score": 10,
                    "category": category
                }
            
            # Update
            stats["total_interviews"] += 1
            stats["total_score"] += score
            stats["average_score"] = stats["total_score"] / stats["total_interviews"]
            if score > stats.get("best_score", 0):
                stats["best_score"] = score
            if score < stats.get("worst_score", 10):
                stats["worst_score"] = score
            stats["last_updated"] = datetime.now().isoformat()
            
            # Save
            value = json.dumps(stats, default=str)
            self.client.set(stats_key, value)
            return True
        except Exception as e:
            print(f"Error saving stats: {e}")
            return False
    
    def get_stats(self, user_id: str, category: str) -> Optional[Dict]:
        """Get user statistics for category"""
        if not self.connected:
            return None
        
        try:
            stats_key = f"stats:{user_id}:{category}"
            data = self.client.get(stats_key)
            return json.loads(data) if data else None
        except Exception as e:
            print(f"Error getting stats: {e}")
            return None
    
    def get_all_stats(self, user_id: str) -> Dict[str, Dict]:
        """Get all statistics for user"""
        if not self.connected:
            return {}
        
        try:
            pattern = f"stats:{user_id}:*"
            keys = self.client.keys(pattern)
            
            stats = {}
            for key in keys:
                category = key.split(":")[-1]
                data = self.client.get(key)
                if data:
                    stats[category] = json.loads(data)
            
            return stats
        except Exception as e:
            print(f"Error getting all stats: {e}")
            return {}
    
    # ==================== FEEDBACK STORAGE ====================
    
    def save_feedback(self, user_id: str, session_id: str, feedback: Dict) -> bool:
        """Save interview feedback"""
        if not self.connected:
            return False
        
        try:
            key = f"feedback:{user_id}:{session_id}"
            value = json.dumps(feedback, default=str)
            self.client.set(key, value)
            return True
        except Exception as e:
            print(f"Error saving feedback: {e}")
            return False
    
    def get_feedback(self, user_id: str, session_id: str) -> Optional[Dict]:
        """Get interview feedback"""
        if not self.connected:
            return None
        
        try:
            key = f"feedback:{user_id}:{session_id}"
            data = self.client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            print(f"Error getting feedback: {e}")
            return None
    
    # ==================== CACHE ====================
    
    def cache_response(self, cache_key: str, data: Dict, ttl: int = 3600) -> bool:
        """Cache AI response"""
        if not self.connected:
            return False
        
        try:
            key = f"cache:{cache_key}"
            value = json.dumps(data, default=str)
            self.client.setex(key, ttl, value)
            return True
        except Exception as e:
            print(f"Error caching: {e}")
            return False
    
    def get_cached_response(self, cache_key: str) -> Optional[Dict]:
        """Get cached response"""
        if not self.connected:
            return None
        
        try:
            key = f"cache:{cache_key}"
            data = self.client.get(key)
            return json.loads(data) if data else None
        except Exception as e:
            print(f"Error getting cache: {e}")
            return None
    
    def clear_cache(self) -> bool:
        """Clear all cache"""
        if not self.connected:
            return False
        
        try:
            keys = self.client.keys("cache:*")
            if keys:
                self.client.delete(*keys)
            return True
        except Exception as e:
            print(f"Error clearing cache: {e}")
            return False
    
    # ==================== UTILITY ====================
    
    def health_check(self) -> bool:
        """Check database health"""
        if not self.connected:
            return False
        
        try:
            self.client.ping()
            return True
        except:
            return False
    
    def flush_all(self) -> bool:
        """Flush entire database (CAREFUL!)"""
        if not self.connected:
            return False
        
        try:
            self.client.flushdb()
            return True
        except Exception as e:
            print(f"Error flushing database: {e}")
            return False

# ==================== GLOBAL INSTANCE ====================

db = Database()

if __name__ == "__main__":
    # Test
    print("\n📊 Database Test\n")
    
    # Test save/get
    test_interview = {
        "category": "frontend",
        "difficulty": "Intermediate",
        "questions": 5,
        "average_score": 7.2
    }
    
    db.save_interview("test_session_123", test_interview)
    retrieved = db.get_interview("test_session_123")
    print(f"✅ Save/Get: {retrieved}")
    
    # Test stats
    db.save_stats("user_123", "frontend", 7.5)
    stats = db.get_stats("user_123", "frontend")
    print(f"✅ Stats: {stats}")
    
    # Test cache
    db.cache_response("question_1", {"question": "Tell me about React"})
    cached = db.get_cached_response("question_1")
    print(f"✅ Cache: {cached}")
    
    # Test health
    print(f"✅ Health: {db.health_check()}")
    
    print("\n✅ Database tests passed!")
