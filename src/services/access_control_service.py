"""
Access control service for Phase 3.
Decides ALLOW/DENY based on similarity score and user status.
"""
import logging
from typing import Optional, Dict, Any, Tuple
from datetime import datetime

from src.config import settings
from src.database.mysql_repo import MySQLRepository
from src.schemas.access_log import AccessLog

logger = logging.getLogger(__name__)


class AccessControlService:
    """
    Service for access control decisions.
    
    Compares similarity score with threshold and validates user status
    to determine access: ALLOW or DENY.
    """
    
    def __init__(self, mysql_repo: MySQLRepository = None):
        """
        Initialize access control service.
        
        Args:
            mysql_repo: MySQLRepository instance for user status validation
        """
        self.mysql_repo = mysql_repo
        self.access_threshold = getattr(settings, 'ACCESS_THRESHOLD', settings.SIMILARITY_THRESHOLD)
        
        logger.info(f"AccessControlService initialized: Threshold = {self.access_threshold}")
    
    def decide_access(self, 
                     is_known: bool,
                     match_info: Optional[Dict[str, Any]] = None,
                     similarity_score: Optional[float] = None) -> Tuple[str, Dict[str, Any]]:
        """
        Decide access: ALLOW or DENY.
        
        Access Control Logic:
        1. Compare similarity score with threshold
        2. Validate user status (active / blocked)
        3. Return decision: ALLOW / DENY
        
        Args:
            is_known: Whether face was recognized (known)
            match_info: Match information from recognition (contains user_id, score, etc.)
            similarity_score: Similarity score (can be from match_info or separate)
            
        Returns:
            Tuple of (decision: str, decision_info: dict)
            decision: "ALLOW" or "DENY"
            decision_info: Dictionary with decision details
        """
        decision_info = {
            'is_known': is_known,
            'similarity_score': similarity_score,
            'user_id': None,
            'user_status': None,
            'reason': None
        }
        
        # If face is unknown, deny access
        if not is_known or match_info is None:
            decision_info['reason'] = 'Unknown face'
            logger.debug("Access DENIED: Unknown face")
            return "DENY", decision_info
        
        # Extract similarity score and user ID from match_info
        score = match_info.get('score', 0.0) if similarity_score is None else similarity_score
        user_id = match_info.get('metadata', {}).get('user_id') if match_info.get('metadata') else None
        
        # If no user_id in metadata, try to extract from match_info directly
        if user_id is None:
            user_id = match_info.get('id')  # Use Qdrant point ID as fallback
        
        decision_info['similarity_score'] = score
        decision_info['user_id'] = user_id
        
        # Step 1: Check similarity score threshold
        if score < self.access_threshold:
            decision_info['reason'] = f'Similarity score ({score:.3f}) below threshold ({self.access_threshold})'
            logger.debug(f"Access DENIED: Score {score:.3f} < {self.access_threshold}")
            return "DENY", decision_info
        
        # Step 2: Validate user status (if MySQL repo is available)
        if self.mysql_repo and self.mysql_repo.is_initialized() and user_id:
            user_status = self.mysql_repo.get_user_status(user_id)
            decision_info['user_status'] = user_status
            
            if user_status == 'blocked':
                decision_info['reason'] = f'User {user_id} is blocked'
                logger.info(f"Access DENIED: User {user_id} is blocked")
                return "DENY", decision_info
            
            if user_status != 'active':
                # If status is not active and not blocked, deny (safety first)
                decision_info['reason'] = f'User {user_id} status is {user_status} (not active)'
                logger.warning(f"Access DENIED: User {user_id} status is {user_status}")
                return "DENY", decision_info
        else:
            # If no MySQL repo, assume user is active (default behavior)
            decision_info['user_status'] = 'active'  # Assumed
            logger.debug("MySQL repo not available, assuming user is active")
        
        # All checks passed - allow access
        decision_info['reason'] = 'Access granted'
        logger.info(f"Access ALLOWED: User {user_id}, Score: {score:.3f}")
        return "ALLOW", decision_info
    
    def create_access_log(self,
                         camera_id: int,
                         decision: str,
                         decision_info: Dict[str, Any],
                         timestamp: datetime = None) -> AccessLog:
        """
        Create access log entry.
        
        Args:
            camera_id: Camera ID
            decision: Decision ("ALLOW" or "DENY")
            decision_info: Decision information dictionary
            timestamp: Timestamp (default: current time)
            
        Returns:
            AccessLog instance
        """
        if timestamp is None:
            timestamp = datetime.now()
        
        return AccessLog(
            camera_id=camera_id,
            timestamp=timestamp,
            user_id=decision_info.get('user_id'),
            similarity_score=decision_info.get('similarity_score'),
            decision=decision,
            is_known=decision_info.get('is_known', False),
            match_id=decision_info.get('user_id')  # Use user_id as match_id
        )
