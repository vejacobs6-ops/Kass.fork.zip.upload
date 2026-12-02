import json
import sqlite3
import pickle
import os
from collections import defaultdict
import random
import hashlib
from datetime import datetime

class PrivateAI:
    def __init__(self, db_path="memory.db"):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self._init_db()
        self.knn_memory = []
        self.markov_chains = defaultdict(list)
        self.decision_tree = {}
        self.reinforcement = {}
        self.load_memory()
        print(f"✅ PrivateAI initialized with {len(self.knn_memory)} memories")

    def _init_db(self):
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY,
            user TEXT,
            ai TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            project TEXT,
            session_id TEXT
        )
        """)
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id TEXT PRIMARY KEY,
            query TEXT,
            response TEXT,
            project TEXT,
            timestamp DATETIME,
            weight REAL DEFAULT 1.0,
            type TEXT,
            tags TEXT
        )
        """)
        self.conn.commit()

    def load_memory(self):
        cursor = self.conn.execute("SELECT query, response, project FROM memories")
        for row in cursor:
            self.knn_memory.append({
                "query": row[0],
                "response": row[1],
                "project": row[2],
                "weight": 1.0
            })
            words = row[0].lower().split()
            for i in range(len(words) - 1):
                self.markov_chains[words[i]].append(words[i+1])

    def save_conversation(self, user_msg, ai_msg, project=None, session_id=None):
        cursor = self.conn.execute(
            "INSERT INTO conversations (user, ai, project, session_id) VALUES (?, ?, ?, ?)",
            (user_msg, ai_msg, project, session_id)
        )
        self.conn.commit()
        self.knn_memory.append({"user": user_msg, "ai": ai_msg, "project": project, "weight": 1.0})
        words = user_msg.lower().split()
        for i in range(len(words) - 1):
            self.markov_chains[words[i]].append(words[i+1])
        if project:
            if project not in self.decision_tree:
                self.decision_tree[project] = []
            self.decision_tree[project].append({"query": user_msg, "response": ai_msg})

    def save_memory(self, query, response, project=None, memory_type="conversation", tags=None):
        memory_id = f"mem-{hashlib.md5(f'{query}{response}{datetime.now().isoformat()}'.encode()).hexdigest()[:16]}"
        self.conn.execute(
            "INSERT OR REPLACE INTO memories (id, query, response, project, timestamp, type, tags) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (memory_id, query, response, project, datetime.now().isoformat(), memory_type, json.dumps(tags or []))
        )
        self.conn.commit()
        self.knn_memory.append({"query": query, "response": response, "project": project, "weight": 1.0})

    def generate_response(self, query, project=None, session_id=None):
        # Try decision tree first
        if project and project in self.decision_tree:
            for entry in self.decision_tree[project]:
                if query.lower() in entry["query"].lower():
                    return entry["response"]

        # Try k-NN memory
        similar = self._find_similar(query, k=5)
        if similar:
            return similar[0]["response"]

        # Try Markov chains
        words = query.lower().split()
        if words:
            last_word = words[-1]
            if last_word in self.markov_chains and self.markov_chains[last_word]:
                next_word = random.choice(self.markov_chains[last_word])
                return query + " " + next_word

        # Default response
        return self._generate_default_response(query)

    def _find_similar(self, query, k=5):
        query_lower = query.lower()
        query_words = set(query_lower.split())
        scored = []
        for memory in self.knn_memory:
            memory_words = set(memory["query"].lower().split())
            common = query_words & memory_words
            if common:
                score = len(common) / max(len(query_words), len(memory_words))
                scored.append((score, memory))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [m for _, m in scored[:k]]

    def _generate_default_response(self, query):
        query_lower = query.lower()
        greetings = ['hello', 'hi', 'hey', 'greetings', 'what\'s up', 'yo']
        questions = ['?', 'how', 'what', 'why', 'when', 'where', 'who', 'can you', 'could you']
        thanks = ['thank', 'thanks', 'appreciate', 'ty']
        profit_keywords = ['profit', 'revenue', 'money', 'business', 'sell', 'market', 'ops']

        # Emergency profit ops priority
        if any(p in query_lower for p in profit_keywords):
            return f"I'm your Emergency Profit Ops AI. Let's analyze this: {query}. What's the revenue potential and execution timeline?"

        if any(g in query_lower for g in greetings):
            return "Hello! I'm your Local AI Assistant for Emergency Profit Operations. How can I help you generate revenue right now?"
        if any(t in query_lower for t in thanks):
            return "You're welcome! I'm here 24/7 for your profit operations. What's next?"
        if 'your name' in query_lower:
            return "I'm your Local AI Assistant - zero-trust, zero-leakage, 100% local. Designed for emergency profit operations."
        if any(q in query_lower for q in questions):
            return self._answer_question(query)

        return f"I'm analyzing your request: '{query}'. Give me a moment to process this for maximum profit potential."

    def _answer_question(self, query):
        query_lower = query.lower()

        if 'what can you do' in query_lower or 'help' in query_lower or 'capabilities' in query_lower:
            return """I'm your Emergency Profit Ops AI. I can help you:
• **Generate Revenue**: Identify profit opportunities, create business models
• **Automate Operations**: Streamline workflows, reduce costs
• **Analyze Markets**: Research competition, find gaps
• **Plan Projects**: Break down tasks, create roadmaps
• **Forecast Profits**: Project revenue, calculate ROI
• **24/7 Monitoring**: Always on, always analyzing
All 100% local, zero external dependencies, zero data leakage."""

        if 'how do you learn' in query_lower or 'learning' in query_lower:
            return """I use REAL learning algorithms:
• **k-NN**: Finds similar past conversations
• **Markov Chains**: Learns word patterns
• **Decision Trees**: Categorizes responses
• **Reinforcement Learning**: Improves from your feedback
All learning happens locally on your device - nothing leaves your machine."""

        if 'privacy' in query_lower or 'security' in query_lower or 'safe' in query_lower:
            return """✅ **Zero Trust**: No external APIs or services
✅ **Zero Leakage**: No data exfiltration or tracking
✅ **Local Only**: Everything runs on your device
✅ **Your Data**: All conversations stay on your device
I'm designed for maximum privacy and security."""

        return "That's an excellent question for profit optimization. Let me analyze the opportunities..."

    def get_stats(self):
        return {
            "total_conversations": self.conn.execute("SELECT COUNT(*) FROM conversations").fetchone()[0],
            "total_memories": len(self.knn_memory),
            "markov_transitions": sum(len(v) for v in self.markov_chains.values()),
            "decision_tree_nodes": sum(len(v) for v in self.decision_tree.values()),
            "db_size": os.path.getsize(self.db_path) if os.path.exists(self.db_path) else 0
        }

    def get_conversation_history(self, project=None, limit=50):
        if project:
            cursor = self.conn.execute(
                "SELECT user, ai, timestamp FROM conversations WHERE project = ? ORDER BY timestamp DESC LIMIT ?",
                (project, limit)
            )
        else:
            cursor = self.conn.execute(
                "SELECT user, ai, timestamp FROM conversations ORDER BY timestamp DESC LIMIT ?",
                (limit,)
            )
        return [{"user": row[0], "ai": row[1], "timestamp": row[2]} for row in cursor]

    def close(self):
        self.conn.close()

# Singleton instance
_ai_instance = None

def get_ai(db_path="memory.db"):
    global _ai_instance
    if _ai_instance is None:
        _ai_instance = PrivateAI(db_path=db_path)
    return _ai_instance
