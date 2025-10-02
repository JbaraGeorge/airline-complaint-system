"""
Database Manager with Optional LangGraph PostgresSaver
=======================================================
Shows how easy it is to add LangGraph persistence if needed
"""

import os
from typing import Optional, Dict, List, Any
from datetime import datetime
from dotenv import load_dotenv

# SQLAlchemy (existing)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session
from src.models_orm import Base, Ticket, ConversationHistory

# LangGraph PostgresSaver (optional add-on)
try:
    from langgraph.checkpoint.postgres import PostgresSaver
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False

load_dotenv()


class DatabaseWithOptionalLangGraph:
    """
    Database manager that can easily add LangGraph PostgresSaver
    """

    def __init__(self, connection_string: Optional[str] = None, use_langgraph: bool = False):
        """
        Initialize database connections

        Args:
            connection_string: PostgreSQL connection string
            use_langgraph: Whether to also initialize LangGraph PostgresSaver
        """

        # Get connection string
        self.connection_string = connection_string or os.getenv(
            "DATABASE_URL",
            "postgresql://postgres:134679@localhost:5432/airline_complaints"
        )

        # ========================================
        # 1. SQLAlchemy Setup (ALWAYS USED)
        # ========================================
        self.engine = create_engine(
            self.connection_string,
            pool_pre_ping=True,
            pool_size=5,
            max_overflow=10
        )

        # Create tables if they don't exist
        Base.metadata.create_all(self.engine)

        # Session factory
        self.SessionLocal = scoped_session(
            sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        )

        # ========================================
        # 2. LangGraph PostgresSaver (OPTIONAL)
        # ========================================
        self.checkpointer = None
        self.use_langgraph = use_langgraph

        if use_langgraph and LANGGRAPH_AVAILABLE:
            try:
                # Initialize PostgresSaver with same connection
                self.checkpointer = PostgresSaver.from_conn_string(
                    self.connection_string
                )
                print("[OK] LangGraph PostgresSaver initialized")

                # Setup required tables for checkpointing
                self.checkpointer.setup()

            except Exception as e:
                print(f"[WARNING] Could not initialize LangGraph: {e}")
                self.checkpointer = None
                self.use_langgraph = False

    # ========================================
    # EXISTING SQLALCHEMY METHODS (No changes needed!)
    # ========================================

    def create_ticket(self, ticket_data: Dict) -> str:
        """Create a new ticket (unchanged)"""
        session = self.SessionLocal()
        try:
            ticket = Ticket(**ticket_data)
            session.add(ticket)
            session.commit()
            return ticket.ticket_id
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def add_conversation(self, thread_id: str, role: str, content: str, message_type: str = "message"):
        """Add conversation history (unchanged)"""
        session = self.SessionLocal()
        try:
            conversation = ConversationHistory(
                thread_id=thread_id,
                role=role,
                content=content,
                message_type=message_type
            )
            session.add(conversation)
            session.commit()

            # OPTIONAL: Also save to LangGraph if enabled
            if self.use_langgraph and self.checkpointer:
                self._save_to_langgraph(thread_id, role, content)

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_conversation_history(self, thread_id: str) -> List[Dict]:
        """Get conversation history (unchanged)"""
        session = self.SessionLocal()
        try:
            conversations = session.query(ConversationHistory)\
                .filter_by(thread_id=thread_id)\
                .order_by(ConversationHistory.timestamp.asc())\
                .all()
            return [conv.to_dict() for conv in conversations]
        finally:
            session.close()

    # ========================================
    # OPTIONAL LANGGRAPH METHODS (Only if needed)
    # ========================================

    def _save_to_langgraph(self, thread_id: str, role: str, content: str):
        """
        Optional: Save to LangGraph checkpoint
        Only called if use_langgraph=True
        """
        if not self.checkpointer:
            return

        try:
            from langgraph.checkpoint.base import Checkpoint

            # Create a simple checkpoint
            checkpoint = Checkpoint(
                v=1,
                id=f"msg_{datetime.now().isoformat()}",
                ts=datetime.now().isoformat(),
                channel_values={
                    "messages": [{"role": role, "content": content}]
                },
                channel_versions={},
                versions_seen={}
            )

            # Save checkpoint
            config = {"configurable": {"thread_id": thread_id}}
            self.checkpointer.put(config, checkpoint, {}, {})

        except Exception as e:
            # Don't fail if LangGraph save fails
            print(f"[WARNING] LangGraph save failed: {e}")

    def get_langgraph_checkpoints(self, thread_id: str) -> List[Any]:
        """
        Get LangGraph checkpoints if available
        """
        if not self.checkpointer:
            return []

        try:
            config = {"configurable": {"thread_id": thread_id}}
            checkpoints = list(self.checkpointer.list(config))
            return checkpoints
        except:
            return []

    # ========================================
    # Other existing methods stay the same...
    # ========================================

    def get_all_tickets(self) -> List[Dict]:
        """Get all tickets (unchanged)"""
        session = self.SessionLocal()
        try:
            tickets = session.query(Ticket).order_by(Ticket.created_at.desc()).all()
            return [ticket.to_dict() for ticket in tickets]
        finally:
            session.close()


# ========================================
# HOW TO USE
# ========================================

if __name__ == "__main__":
    print("="*70)
    print("DEMONSTRATION: Adding LangGraph is Easy!")
    print("="*70)

    # Option 1: WITHOUT LangGraph (current approach)
    print("\n[1] WITHOUT LangGraph (Current):")
    db_simple = DatabaseWithOptionalLangGraph(use_langgraph=False)
    print("- Using SQLAlchemy only")
    print("- Perfect for linear conversations")
    print("- Minimal overhead")

    # Option 2: WITH LangGraph (if ever needed)
    print("\n[2] WITH LangGraph (If needed later):")
    db_with_lg = DatabaseWithOptionalLangGraph(use_langgraph=True)
    if db_with_lg.checkpointer:
        print("- Using SQLAlchemy + LangGraph")
        print("- Ready for complex workflows")
        print("- Checkpointing available")
    else:
        print("- LangGraph not installed or failed to initialize")
        print("- Falling back to SQLAlchemy only")

    # Test both work the same
    print("\n[3] Both approaches work identically for conversations:")

    test_thread = "test_easy_addition"

    # Add conversation using simple approach
    db_simple.add_conversation(test_thread, "user", "Test message", "complaint")
    print("- Simple: Conversation saved")

    # Add conversation using LangGraph approach
    if db_with_lg.checkpointer:
        db_with_lg.add_conversation(test_thread + "_lg", "user", "Test message", "complaint")
        print("- LangGraph: Conversation saved (with optional checkpointing)")

    print("\n[4] TO SWITCH TO LANGGRAPH:")
    print("Just change one line in api.py:")
    print("  FROM: db = DatabaseWithCheckpointing()")
    print("  TO:   db = DatabaseWithOptionalLangGraph(use_langgraph=True)")
    print("\nThat's it! Everything else stays the same!")

    print("\n" + "="*70)
    print("CONCLUSION: Adding LangGraph later is trivial!")
    print("="*70)