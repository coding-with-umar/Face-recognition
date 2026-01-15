"""
Access log schema for Phase 3: Logging and auditing access attempts.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class AccessLog:
    """
    Schema for access attempt logs.
    
    Every access attempt should log:
    - Camera ID
    - Timestamp
    - Decision (ALLOW / DENY)
    - User ID (if known)
    - Similarity score
    """
    camera_id: int
    timestamp: datetime
    decision: str  # "ALLOW" or "DENY"
    user_id: Optional[str] = None  # User ID from match_info if face is known
    similarity_score: Optional[float] = None  # Similarity score if face is known
    is_known: bool = False  # Whether face was recognized
    match_id: Optional[str] = None  # Match ID from Qdrant if known
    
    def to_dict(self) -> dict:
        """Convert access log to dictionary."""
        return {
            'camera_id': self.camera_id,
            'timestamp': self.timestamp.isoformat() if isinstance(self.timestamp, datetime) else str(self.timestamp),
            'user_id': self.user_id,
            'similarity_score': self.similarity_score,
            'decision': self.decision,
            'is_known': self.is_known,
            'match_id': self.match_id
        }
    
    def __str__(self) -> str:
        """String representation of access log."""
        user_str = f"User: {self.user_id}" if self.user_id else "User: Unknown"
        score_str = f"Score: {self.similarity_score:.3f}" if self.similarity_score is not None else "Score: N/A"
        return (
            f"[AccessLog] Camera: {self.camera_id} | {user_str} | "
            f"{score_str} | Decision: {self.decision} | Time: {self.timestamp}"
        )
