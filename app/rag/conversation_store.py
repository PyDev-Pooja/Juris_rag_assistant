# app/rag/conversation_store.py

import uuid
from typing import Dict, List, Any, Optional
from datetime import datetime, timezone


class ConversationStore:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.sessions: Dict[str, List[Dict[str, Any]]] = {}
        return cls._instance

    def create_session(self) -> str:
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = []
        return session_id

    def add_turn(self, session_id: str, role: str, content: str, citations: Optional[List[Dict[str, Any]]] = None):
        if session_id not in self.sessions:
            self.sessions[session_id] = []
        self.sessions[session_id].append({
            "role": role,
            "content": content,
            "citations": citations or [],
            "timestamp": datetime.now(timezone.utc).isoformat()
        })

    def get_history(self, session_id: str) -> List[Dict[str, Any]]:
        return self.sessions.get(session_id, [])

    def condense_query_with_history(self, current_query: str, history: List[Dict[str, Any]]) -> str:
        """
        If this is a follow-up turn (e.g. 'What is the bail condition for that?'),
        it leverages previous user inquiries so hybrid retrieval doesn't lose context.
        """
        if not history:
            return current_query

        prior_user_queries = [h["content"] for h in history if h.get("role") == "user"]
        if not prior_user_queries:
            return current_query

        last_query = prior_user_queries[-1]
        pronouns = ["it", "that", "this offence", "this offense", "such", "the same", "he", "she"]
        
        # If the user is referring back to previous context via pronouns or short follow-ups
        if any(p in current_query.lower().split() for p in pronouns) or len(current_query.split()) <= 4:
            return f"Regarding '{last_query}': {current_query}"

        return current_query