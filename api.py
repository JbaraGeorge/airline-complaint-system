"""
Simplified Airline Complaint API without LangGraph
===================================================
Direct implementation without workflow complexity
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from contextlib import asynccontextmanager
import uuid
import logging
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

from src.database_with_checkpointing import DatabaseWithCheckpointing
from src.trustcall_processor import TrustCallProcessor

# Load environment variables
load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Category-Based SLA System
CATEGORY_SLA_MAPPING = {
    "safety_concern": {"priority": "critical", "sla_hours": 1, "department": "management"},
    "lost_baggage": {"priority": "high", "sla_hours": 4, "department": "baggage"},
    "flight_cancellation": {"priority": "high", "sla_hours": 4, "department": "refunds"},
    "damaged_baggage": {"priority": "medium", "sla_hours": 24, "department": "baggage"},
    "flight_delay": {"priority": "medium", "sla_hours": 24, "department": "customer_service"},
    "refund_request": {"priority": "medium", "sla_hours": 24, "department": "refunds"},
    "general_inquiry": {"priority": "low", "sla_hours": 48, "department": "customer_service"},
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize resources on startup"""
    logger.info("Initializing simplified complaint system...")
    app.state.db = DatabaseWithCheckpointing()
    app.state.processor = TrustCallProcessor(app.state.db)
    logger.info("System initialized successfully")
    yield
    logger.info("Shutting down...")


app = FastAPI(
    title="Airline Complaint System - Simplified v2",
    description="Direct implementation without LangGraph complexity",
    version="5.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ComplaintRequest(BaseModel):
    message: str = Field(..., description="The customer's complaint message")
    thread_id: Optional[str] = Field(None, description="Thread ID for conversation continuity")
    user_email: str = Field(..., description="User email for multi-conversation support (required for user identification)")
    user_role: Optional[str] = Field("user", description="User role: 'admin' or 'user' (default: 'user')")


class ComplaintResponse(BaseModel):
    ticket_id: Optional[str]
    thread_id: str
    category: str
    priority: str
    sla_hours: int
    department: str
    response_message: str
    status: str


class TicketQueryRequest(BaseModel):
    """Request model for querying tickets by role"""
    user_email: Optional[str] = Field(None, description="User email (required for non-admin users)", example="customer@example.com")
    user_role: str = Field("user", description="User role: 'admin' or 'user'", example="user")


def process_complaint_simple(message: str, thread_id: str, db: DatabaseWithCheckpointing, processor: TrustCallProcessor, user_email: str, user_role: str = "user") -> Dict[str, Any]:
    """
    Simplified process using TrustCall's action-based approach
    """

    # Get conversation history
    conversation_history = db.get_conversation_history(thread_id)

    # Save user message to conversation history
    db.add_conversation(
        thread_id=thread_id,
        role="user",
        content=message,
        message_type="complaint"
    )

    # Process with TrustCall's advanced action-based system
    logger.info(f"Processing message for thread {thread_id} from user {user_email}")
    result = processor.process_message(
        message=message,
        thread_id=thread_id,
        conversation_history=conversation_history,
        user_email=user_email,
        user_role=user_role
    )

    # The TrustCall processor returns everything we need
    response_message = result.get("response", "Your message has been received.")
    status = result.get("status", "processing")
    ticket_id = result.get("ticket_id")
    missing_fields = result.get("missing_fields", [])

    # Save assistant response to conversation history
    db.add_conversation(
        thread_id=thread_id,
        role="assistant",
        content=response_message,
        message_type="response" if ticket_id else "info_request"
    )

    # Get ticket details if created
    category = "unknown"
    priority = "medium"
    sla_hours = 24
    department = "customer_service"

    if ticket_id:
        ticket = db.get_ticket_by_id(ticket_id)
        if ticket:
            category = ticket.get("category", "unknown").lower().replace(" ", "_")
            priority = ticket.get("priority", "MEDIUM").lower()
            department = ticket.get("assigned_team", "Customer Service").lower().replace(" ", "_")

            # Calculate SLA hours from deadline
            if ticket.get("sla_deadline"):
                from datetime import datetime
                sla_deadline = ticket["sla_deadline"]
                if isinstance(sla_deadline, str):
                    sla_deadline = datetime.fromisoformat(sla_deadline.replace("Z", "+00:00"))
                time_diff = sla_deadline - datetime.now()
                sla_hours = max(1, int(time_diff.total_seconds() / 3600))

    return {
        "ticket_id": ticket_id,
        "thread_id": thread_id,
        "category": category,
        "priority": priority,
        "sla_hours": sla_hours,
        "department": department,
        "response_message": response_message,
        "status": status
    }


@app.post("/api/v5/complaint", response_model=ComplaintResponse)
async def process_complaint(request: ComplaintRequest):
    """
    Process complaint without LangGraph complexity
    """
    try:
        thread_id = request.thread_id or f"thread_{uuid.uuid4().hex[:8]}"

        result = process_complaint_simple(
            message=request.message,
            thread_id=thread_id,
            db=app.state.db,
            processor=app.state.processor,
            user_email=request.user_email,
            user_role=request.user_role or "user"
        )

        return ComplaintResponse(**result)

    except Exception as e:
        logger.error(f"Error processing complaint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v5/tickets")
async def get_all_tickets():
    """Get all tickets"""
    try:
        tickets = app.state.db.get_all_tickets()
        return {"tickets": tickets, "count": len(tickets)}
    except Exception as e:
        logger.error(f"Error getting tickets: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v5/thread/{thread_id}/history")
async def get_thread_history(thread_id: str):
    """Get conversation history for a thread"""
    try:
        history = app.state.db.get_conversation_history(thread_id)

        # Check if we can use PostgresSaver checkpoints if needed
        checkpoints = []
        if hasattr(app.state.db, 'checkpointer'):
            checkpoints = app.state.db.list_thread_checkpoints(thread_id)

        return {
            "thread_id": thread_id,
            "conversation_history": history,
            "message_count": len(history),
            "has_checkpoints": len(checkpoints) > 0
        }
    except Exception as e:
        logger.error(f"Error getting thread history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v5/user/{user_email}/tickets")
async def get_user_tickets(user_email: str):
    """Get all tickets for a specific user"""
    try:
        tickets = app.state.db.get_tickets_by_user(user_email)
        return {
            "user_email": user_email,
            "tickets": tickets,
            "count": len(tickets)
        }
    except Exception as e:
        logger.error(f"Error getting user tickets: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v5/user/{user_email}/threads")
async def get_user_threads(user_email: str):
    """Get all conversation threads for a specific user"""
    try:
        threads = app.state.db.get_threads_by_user(user_email)
        return {
            "user_email": user_email,
            "threads": threads,
            "count": len(threads)
        }
    except Exception as e:
        logger.error(f"Error getting user threads: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v5/tickets/clear")
async def clear_tickets():
    """Clear all tickets (for testing)"""
    try:
        app.state.db.clear_all_tickets()
        return {"message": "All tickets cleared"}
    except Exception as e:
        logger.error(f"Error clearing tickets: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v5/database/clear-all")
async def clear_all_data():
    """Complete database reset - clears all tickets and conversation history"""
    try:
        result = app.state.db.clear_all_data()
        return {
            "message": "Database completely cleared",
            "details": result
        }
    except Exception as e:
        logger.error(f"Error clearing database: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v5/conversations/clear")
async def clear_all_conversations():
    """Clear all conversation history while keeping tickets"""
    try:
        app.state.db.clear_conversation_history()
        return {"message": "All conversation history cleared"}
    except Exception as e:
        logger.error(f"Error clearing conversations: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v5/thread/{thread_id}/clear")
async def clear_thread_history(thread_id: str):
    """Clear conversation history for a specific thread"""
    try:
        app.state.db.clear_conversation_history(thread_id)
        return {"message": f"Conversation history for thread {thread_id} cleared"}
    except Exception as e:
        logger.error(f"Error clearing thread history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v5/tickets/query")
async def query_tickets_with_role(request: TicketQueryRequest):
    """
    Query tickets based on user role
    - Admin: Can see all tickets
    - User: Can only see their own tickets
    """
    try:
        user_email = request.user_email
        user_role = request.user_role

        if user_role == "admin":
            # Admin can see all tickets
            tickets = app.state.db.get_all_tickets()
            return {
                "role": "admin",
                "access": "all_tickets",
                "tickets": tickets,
                "count": len(tickets)
            }
        else:
            # Regular user can only see their own tickets
            if not user_email:
                raise HTTPException(status_code=400, detail="user_email required for non-admin users")

            tickets = app.state.db.get_tickets_by_user(user_email)
            return {
                "role": "user",
                "access": "own_tickets_only",
                "user_email": user_email,
                "tickets": tickets,
                "count": len(tickets)
            }
    except Exception as e:
        logger.error(f"Error querying tickets: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v5/admin/dashboard")
async def admin_dashboard(admin_key: Optional[str] = None):
    """
    Admin dashboard with statistics (requires admin_key)
    Admin key is loaded from ADMIN_SECRET_KEY in .env file
    """
    # Check admin key from environment variable
    expected_admin_key = os.getenv("ADMIN_SECRET_KEY", "admin_secret_key")
    if admin_key != expected_admin_key:
        raise HTTPException(status_code=403, detail="Unauthorized")

    try:
        all_tickets = app.state.db.get_all_tickets()

        # Calculate statistics
        stats = {
            "total_tickets": len(all_tickets),
            "open_tickets": sum(1 for t in all_tickets if t.get("status") == "OPEN"),
            "resolved_tickets": sum(1 for t in all_tickets if t.get("status") == "RESOLVED"),
            "critical_tickets": sum(1 for t in all_tickets if t.get("priority") == "CRITICAL"),
            "high_priority": sum(1 for t in all_tickets if t.get("priority") == "HIGH"),
            "categories": {}
        }

        # Count by category
        for ticket in all_tickets:
            category = ticket.get("category", "Unknown")
            stats["categories"][category] = stats["categories"].get(category, 0) + 1

        # Get unique users
        unique_users = set(t.get("user_email") for t in all_tickets if t.get("user_email"))

        return {
            "statistics": stats,
            "unique_users": len(unique_users),
            "recent_tickets": all_tickets[:10]  # Last 10 tickets
        }
    except Exception as e:
        logger.error(f"Error getting admin dashboard: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v5/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "5.0.0",
        "architecture": "Simplified (No LangGraph)",
        "persistence": "PostgreSQL with SQLAlchemy",
        "checkpointer": "Available if needed"
    }


@app.get("/")
async def root():
    """API Information"""
    return {
        "name": "Airline Complaint System - Simplified",
        "version": "5.0.0",
        "description": "Direct implementation without LangGraph workflow complexity",
        "benefits": [
            "Simpler code",
            "Faster execution",
            "Easier to debug",
            "Still has full conversation history",
            "PostgresSaver available if needed"
        ],
        "endpoints": {
            "POST /api/v5/complaint": "Process complaint (requires user_email)",
            "GET /api/v5/tickets": "Get all tickets",
            "GET /api/v5/user/{email}/tickets": "Get tickets for specific user",
            "GET /api/v5/user/{email}/threads": "Get threads for specific user",
            "GET /api/v5/thread/{id}/history": "Get thread history",
            "DELETE /api/v5/tickets/clear": "Clear all tickets",
            "DELETE /api/v5/database/clear-all": "Complete database reset",
            "DELETE /api/v5/conversations/clear": "Clear all conversation history",
            "DELETE /api/v5/thread/{id}/clear": "Clear specific thread history",
            "GET /api/v5/health": "Health check",
            "/docs": "API documentation"
        }
    }


if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", "8080"))  # GCP Cloud Run uses PORT env var, defaults to 8080
    uvicorn.run("api:app", host="0.0.0.0", port=port, reload=True)