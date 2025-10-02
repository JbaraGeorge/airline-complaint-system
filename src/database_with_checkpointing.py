"""
Database Manager with PostgreSQL Checkpointing
==============================================
Combines SQLAlchemy ORM with PostgresSaver for conversation persistence.
"""

import os
from typing import Optional, Dict, List, Any
from datetime import datetime
from dotenv import load_dotenv

# SQLAlchemy (existing)
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, scoped_session
from src.models_orm import Base, Ticket, ConversationHistory

# Checkpointing removed - using simplified architecture

load_dotenv()


class DatabaseWithCheckpointing:
    """
    Database manager that combines:
    1. SQLAlchemy for structured data (tickets, conversations)
    2. PostgresSaver for conversation checkpointing (thread persistence)
    """

    def __init__(self, connection_string: Optional[str] = None):
        """Initialize database connections"""

        # Get connection string
        self.connection_string = connection_string or os.getenv(
            "DATABASE_URL",
            "postgresql://postgres:134679@localhost:5432/airline_complaints"
        )

        # ========================================
        # 1. SQLAlchemy Setup (Existing)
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

        # Checkpointing removed - simplified architecture without LangGraph


    # ========================================
    # SQLAlchemy Methods (Existing)
    # ========================================

    def create_ticket(self, ticket_data: Dict) -> str:
        """Create a new ticket"""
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

    def get_ticket_by_id(self, ticket_id: str) -> Optional[Dict]:
        """Get ticket by ID"""
        session = self.SessionLocal()
        try:
            ticket = session.query(Ticket).filter_by(ticket_id=ticket_id).first()
            return ticket.to_dict() if ticket else None
        finally:
            session.close()

    def get_ticket_by_thread(self, thread_id: str) -> Optional[Dict]:
        """Get ticket by thread ID"""
        session = self.SessionLocal()
        try:
            ticket = session.query(Ticket).filter_by(thread_id=thread_id).first()
            return ticket.to_dict() if ticket else None
        finally:
            session.close()

    def update_ticket(self, ticket_id: str, updates: Dict) -> bool:
        """Update ticket fields"""
        session = self.SessionLocal()
        try:
            ticket = session.query(Ticket).filter_by(ticket_id=ticket_id).first()
            if ticket:
                for key, value in updates.items():
                    setattr(ticket, key, value)
                ticket.updated_at = datetime.utcnow()
                session.commit()
                return True
            return False
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_all_tickets(self) -> List[Dict]:
        """Get all tickets"""
        session = self.SessionLocal()
        try:
            tickets = session.query(Ticket).order_by(Ticket.created_at.desc()).all()
            return [ticket.to_dict() for ticket in tickets]
        finally:
            session.close()

    def get_tickets_by_user(self, user_email: str) -> List[Dict]:
        """Get all tickets for a specific user"""
        session = self.SessionLocal()
        try:
            tickets = session.query(Ticket).filter_by(user_email=user_email)\
                .order_by(Ticket.created_at.desc()).all()
            return [ticket.to_dict() for ticket in tickets]
        finally:
            session.close()

    def get_threads_by_user(self, user_email: str) -> List[Dict]:
        """Get all conversation threads for a specific user"""
        session = self.SessionLocal()
        try:
            # Get unique threads with latest activity
            threads = session.query(Ticket.thread_id, Ticket.ticket_id,
                                  Ticket.status, Ticket.created_at, Ticket.category)\
                .filter_by(user_email=user_email)\
                .order_by(Ticket.created_at.desc()).all()

            return [
                {
                    "thread_id": t.thread_id,
                    "ticket_id": t.ticket_id,
                    "status": t.status,
                    "category": t.category,
                    "created_at": t.created_at.isoformat() if t.created_at else None
                }
                for t in threads
            ]
        finally:
            session.close()

    def add_conversation(self, thread_id: str, role: str, content: str, message_type: str = "message"):
        """Add conversation history"""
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
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_conversation_history(self, thread_id: str) -> List[Dict]:
        """Get conversation history for a thread"""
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
    # Utility Methods
    # ========================================

    def get_ticket_stats(self) -> Dict:
        """Get ticket statistics"""
        session = self.SessionLocal()
        try:
            total_tickets = session.query(Ticket).count()
            open_tickets = session.query(Ticket).filter_by(status="OPEN").count()
            resolved_tickets = session.query(Ticket).filter_by(status="RESOLVED").count()

            return {
                "total_tickets": total_tickets,
                "open_tickets": open_tickets,
                "resolved_tickets": resolved_tickets
            }
        finally:
            session.close()

    def search_tickets(self, search_term: str) -> List[Dict]:
        """Search tickets by term"""
        session = self.SessionLocal()
        try:
            search_pattern = f"%{search_term}%"
            tickets = session.query(Ticket).filter(
                (Ticket.passenger_name.ilike(search_pattern)) |
                (Ticket.passenger_email.ilike(search_pattern)) |
                (Ticket.flight_number.ilike(search_pattern)) |
                (Ticket.complaint_text.ilike(search_pattern))
            ).all()
            return [ticket.to_dict() for ticket in tickets]
        finally:
            session.close()

    def clear_all_tickets(self):
        """Clear all tickets and conversations (for testing)"""
        session = self.SessionLocal()
        try:
            # Clear conversations first (foreign key)
            session.query(ConversationHistory).delete()
            # Then clear tickets
            session.query(Ticket).delete()
            session.commit()

            count = session.query(Ticket).count()
            return count

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def clear_all_data(self):
        """Complete database reset - clears all tables"""
        session = self.SessionLocal()
        try:
            # Clear all tables in order (respecting foreign keys)
            session.query(ConversationHistory).delete()
            session.query(Ticket).delete()

            # If analytics table exists, clear it too
            try:
                from src.models_orm import Analytics
                session.query(Analytics).delete()
            except:
                pass

            session.commit()

            return {
                "tickets_remaining": session.query(Ticket).count(),
                "conversations_remaining": session.query(ConversationHistory).count(),
                "status": "cleared"
            }

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def clear_conversation_history(self, thread_id: str = None):
        """Clear conversation history for a specific thread or all threads"""
        session = self.SessionLocal()
        try:
            if thread_id:
                # Clear specific thread
                session.query(ConversationHistory).filter_by(thread_id=thread_id).delete()
            else:
                # Clear all conversation history
                session.query(ConversationHistory).delete()

            session.commit()
            return True

        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()


# ========================================
# Usage Example
# ========================================

if __name__ == "__main__":
    # Initialize database with checkpointing
    db = DatabaseWithCheckpointing()

    # Create a ticket (existing functionality)
    ticket_id = db.create_ticket({
        "thread_id": "thread_001",
        "passenger_name": "John Doe",
        "passenger_email": "john@example.com",
        "flight_number": "AA123",
        "complaint_type": "Lost Baggage",
        "complaint_text": "My luggage was lost!",
        "priority": "high",
        "status": "open"
    })
    print(f"[OK] Created ticket: {ticket_id}")

    # Add conversation
    db.add_conversation(
        thread_id="thread_001",
        role="user",
        content="My luggage was lost on flight AA123",
        message_type="complaint"
    )

    # The checkpointer will be used automatically by LangGraph
    # when you compile a graph with this database's checkpointer:
    #
    # from langgraph.graph import StateGraph
    # workflow = StateGraph(State)
    # app = workflow.compile(checkpointer=db.checkpointer)
    #
    # Then when you invoke the graph:
    # app.invoke(input, {"configurable": {"thread_id": "thread_001"}})
    #
    # It will automatically save checkpoints at each step!

    # Get stats
    stats = db.get_ticket_stats()
    print(f"\n[STATS] Database stats: {stats}")