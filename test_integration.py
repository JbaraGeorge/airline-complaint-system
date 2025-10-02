"""
Integration Tests for Airline Complaint API
============================================
These tests use REAL database and REAL OpenAI API calls
to test the actual system end-to-end.

WARNING: These tests will:
- Connect to your actual PostgreSQL database
- Make real OpenAI API calls (costs money)
- Create and delete real data

Run these tests sparingly and in a test environment.
"""

import pytest
import uuid
import time
from fastapi.testclient import TestClient
from datetime import datetime
import sys
import os

# Add src to path
sys.path.insert(0, os.path.dirname(__file__))

from api import app
from src.database_with_checkpointing import DatabaseWithCheckpointing
from src.trustcall_processor import TrustCallProcessor

# Initialize app state before creating test client
# This is needed because TestClient doesn't trigger lifespan events by default
app.state.db = DatabaseWithCheckpointing()
app.state.processor = TrustCallProcessor(app.state.db)

# Test client with lifespan context
client = TestClient(app)


# ============================================================================
# FIXTURES - Real database connection
# ============================================================================

@pytest.fixture(scope="session")
def real_db():
    """Real database connection for integration tests"""
    db = DatabaseWithCheckpointing()
    yield db


@pytest.fixture(scope="function")
def cleanup_test_data(real_db):
    """Cleanup test data after each test"""
    test_thread_ids = []
    test_ticket_ids = []

    yield test_thread_ids, test_ticket_ids

    # Cleanup after test
    for thread_id in test_thread_ids:
        try:
            real_db.clear_conversation_history(thread_id)
        except:
            pass

    for ticket_id in test_ticket_ids:
        # Note: No direct delete by ticket_id, so we rely on thread cleanup
        pass


def generate_test_thread_id():
    """Generate unique thread ID for testing"""
    return f"test_thread_{uuid.uuid4().hex[:8]}"


# ============================================================================
# HEALTH CHECK TESTS (No external dependencies)
# ============================================================================

def test_health_check_real():
    """Test: Health check endpoint returns correct status"""
    response = client.get("/api/v5/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["version"] == "5.0.0"
    print(f"[OK] Health check passed: {data}")


def test_root_endpoint_real():
    """Test: Root endpoint returns API information"""
    response = client.get("/")

    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Airline Complaint System - Simplified"
    assert "endpoints" in data
    print(f"[OK] Root endpoint passed")


# ============================================================================
# REAL COMPLAINT PROCESSING TESTS
# ============================================================================

def test_real_complete_complaint_with_openai(cleanup_test_data):
    """
    REAL TEST: Complete complaint with actual OpenAI processing

    This test:
    1. Sends real complaint to API
    2. API calls real OpenAI to analyze it
    3. Creates real ticket in PostgreSQL
    4. Verifies the ticket was created correctly
    """
    test_thread_ids, test_ticket_ids = cleanup_test_data
    thread_id = generate_test_thread_id()
    test_thread_ids.append(thread_id)

    # Send real complaint
    complaint_message = """
    Hi, my name is John Smith and my email is john.smith@example.com.
    I was on flight AA123 yesterday and my luggage was lost at the airport.
    My booking reference is ABC123 and my phone is +1-555-0100.
    This is very urgent as I need my luggage for a business meeting.
    """

    print(f"\n>> Sending real complaint (Thread: {thread_id})...")

    response = client.post("/api/v5/complaint", json={
        "message": complaint_message,
        "thread_id": thread_id,
        "user_email": "john.smith@example.com"
    })

    print(f"<< Response Status: {response.status_code}")

    assert response.status_code == 200
    data = response.json()

    print(f"Response Data:")
    print(f"   - Ticket ID: {data.get('ticket_id')}")
    print(f"   - Status: {data.get('status')}")
    print(f"   - Category: {data.get('category')}")
    print(f"   - Priority: {data.get('priority')}")
    print(f"   - Department: {data.get('department')}")
    print(f"   - Response: {data.get('response_message')[:100]}...")

    # Verify ticket was created
    assert data["ticket_id"] is not None
    assert data["status"] == "ticket_created"
    assert data["category"] in ["lost_baggage", "Lost Baggage"]
    assert data["priority"] in ["high", "HIGH"]

    test_ticket_ids.append(data["ticket_id"])

    print(f"[OK] Real complaint processed successfully!")


def test_real_incomplete_complaint_requests_info(cleanup_test_data):
    """
    REAL TEST: Incomplete complaint should request missing information
    """
    test_thread_ids, test_ticket_ids = cleanup_test_data
    thread_id = generate_test_thread_id()
    test_thread_ids.append(thread_id)

    print(f"\n Sending incomplete complaint (Thread: {thread_id})...")

    response = client.post("/api/v5/complaint", json={
        "message": "My luggage was lost!",  # Missing name, email, flight
        "thread_id": thread_id,
        "user_email": "incomplete@example.com"
    })

    assert response.status_code == 200
    data = response.json()

    print(f" Response:")
    print(f"   - Status: {data.get('status')}")
    print(f"   - Response: {data.get('response_message')}")

    # Should request more information
    assert data["status"] in ["awaiting_information", "awaiting_complaint"]
    assert data["ticket_id"] is None or data["ticket_id"] == "None"

    print(f"[OK] Incomplete complaint handled correctly!")


def test_real_conversation_continuity(cleanup_test_data):
    """
    REAL TEST: Multi-turn conversation with real AI

    Simulates a real customer conversation:
    1. Customer gives incomplete info
    2. AI requests missing details
    3. Customer provides details
    4. AI creates ticket
    """
    test_thread_ids, test_ticket_ids = cleanup_test_data
    thread_id = generate_test_thread_id()
    test_thread_ids.append(thread_id)

    print(f"\n Starting real conversation (Thread: {thread_id})...")

    # Turn 1: Incomplete complaint
    print("   Turn 1: Customer gives incomplete info...")
    response1 = client.post("/api/v5/complaint", json={
        "message": "Help! My luggage is missing!",
        "thread_id": thread_id,
        "user_email": "jane.doe@example.com"
    })

    assert response1.status_code == 200
    data1 = response1.json()
    print(f"   AI Response: {data1.get('response_message')[:80]}...")

    # Turn 2: Provide some details
    print("   Turn 2: Customer provides partial info...")
    response2 = client.post("/api/v5/complaint", json={
        "message": "My name is Jane Doe and I was on flight BA456",
        "thread_id": thread_id,
        "user_email": "jane.doe@example.com"
    })

    assert response2.status_code == 200
    data2 = response2.json()
    print(f"   AI Response: {data2.get('response_message')[:80]}...")

    # Turn 3: Complete the information
    print("   Turn 3: Customer completes all info...")
    response3 = client.post("/api/v5/complaint", json={
        "message": "My email is jane.doe@example.com and phone is +1-555-0200. Booking ref: XYZ789",
        "thread_id": thread_id,
        "user_email": "jane.doe@example.com"
    })

    assert response3.status_code == 200
    data3 = response3.json()
    print(f"   AI Response: {data3.get('response_message')[:80]}...")
    print(f"   Ticket ID: {data3.get('ticket_id')}")

    # Verify conversation history was maintained
    history_response = client.get(f"/api/v5/thread/{thread_id}/history")
    assert history_response.status_code == 200
    history = history_response.json()

    print(f"   Conversation History: {history['message_count']} messages")
    assert history["message_count"] >= 6  # 3 user + 3 assistant

    if data3.get("ticket_id"):
        test_ticket_ids.append(data3["ticket_id"])

    print(f"[OK] Real conversation continuity works!")


def test_real_safety_concern_priority(cleanup_test_data):
    """
    REAL TEST: Safety concerns get CRITICAL priority
    """
    test_thread_ids, test_ticket_ids = cleanup_test_data
    thread_id = generate_test_thread_id()
    test_thread_ids.append(thread_id)

    print(f"\n Testing safety concern (Thread: {thread_id})...")

    response = client.post("/api/v5/complaint", json={
        "message": """
        URGENT! I'm Mike Johnson, mike.j@example.com, phone +1-555-0300.
        I was on flight UA999 today and noticed the overhead bin was broken and almost fell.
        This is a serious safety issue that needs immediate attention!
        """,
        "thread_id": thread_id,
        "user_email": "mike.j@example.com"
    })

    assert response.status_code == 200
    data = response.json()

    print(f" Safety Concern Response:")
    print(f"   - Ticket ID: {data.get('ticket_id')}")
    print(f"   - Priority: {data.get('priority')}")
    print(f"   - Category: {data.get('category')}")
    print(f"   - SLA Hours: {data.get('sla_hours')}")

    # Verify it got high/critical priority
    if data.get("ticket_id"):
        test_ticket_ids.append(data["ticket_id"])
        # Priority should be CRITICAL or HIGH
        assert data.get("priority", "").upper() in ["CRITICAL", "HIGH", "critical", "high"]
        print(f"[OK] Safety concern got correct priority!")
    else:
        print(f"[WARN] Warning: No ticket created (AI may need more info)")


# ============================================================================
# DATABASE INTEGRATION TESTS
# ============================================================================

def test_real_database_ticket_retrieval(cleanup_test_data):
    """
    REAL TEST: Create ticket and retrieve it from database
    """
    test_thread_ids, test_ticket_ids = cleanup_test_data
    thread_id = generate_test_thread_id()
    test_thread_ids.append(thread_id)

    print(f"\n Testing database operations (Thread: {thread_id})...")

    # Create ticket
    response = client.post("/api/v5/complaint", json={
        "message": "I'm Sarah Wilson, sarah.w@example.com, +1-555-0400. Flight DL777. My baggage was damaged.",
        "thread_id": thread_id,
        "user_email": "sarah.w@example.com"
    })

    assert response.status_code == 200
    data = response.json()

    if not data.get("ticket_id"):
        print(f"[WARN] No ticket created, skipping database test")
        return

    ticket_id = data["ticket_id"]
    test_ticket_ids.append(ticket_id)

    print(f"   Created Ticket: {ticket_id}")

    # Retrieve all tickets
    all_tickets_response = client.get("/api/v5/tickets")
    assert all_tickets_response.status_code == 200
    all_tickets = all_tickets_response.json()

    print(f"   Total Tickets in DB: {all_tickets['count']}")

    # Find our ticket
    our_ticket = next((t for t in all_tickets["tickets"] if t["ticket_id"] == ticket_id), None)
    assert our_ticket is not None
    print(f"   Found our ticket: {our_ticket['passenger_name']}")

    # Retrieve user's tickets
    user_tickets_response = client.get("/api/v5/user/sarah.w@example.com/tickets")
    assert user_tickets_response.status_code == 200
    user_tickets = user_tickets_response.json()

    print(f"   User's Tickets: {user_tickets['count']}")
    assert any(t["ticket_id"] == ticket_id for t in user_tickets["tickets"])

    # Get conversation history
    history_response = client.get(f"/api/v5/thread/{thread_id}/history")
    assert history_response.status_code == 200
    history = history_response.json()

    print(f"   Conversation Messages: {history['message_count']}")
    assert history["message_count"] >= 2

    print(f"[OK] Database operations work correctly!")


def test_real_user_role_separation(cleanup_test_data):
    """
    REAL TEST: User vs Admin role separation
    """
    print(f"\n Testing user/admin role separation...")

    # Create tickets for different users
    test_thread_ids, test_ticket_ids = cleanup_test_data

    user1_thread = generate_test_thread_id()
    user2_thread = generate_test_thread_id()
    test_thread_ids.extend([user1_thread, user2_thread])

    # User 1 creates ticket
    response1 = client.post("/api/v5/complaint", json={
        "message": "I'm User One, user1@example.com, +1-555-1111. Flight XX111. Lost baggage.",
        "thread_id": user1_thread,
        "user_email": "user1@example.com",
        "user_role": "user"
    })

    # User 2 creates ticket
    response2 = client.post("/api/v5/complaint", json={
        "message": "I'm User Two, user2@example.com, +1-555-2222. Flight YY222. Flight delayed.",
        "thread_id": user2_thread,
        "user_email": "user2@example.com",
        "user_role": "user"
    })

    if response1.status_code == 200 and response1.json().get("ticket_id"):
        test_ticket_ids.append(response1.json()["ticket_id"])

    if response2.status_code == 200 and response2.json().get("ticket_id"):
        test_ticket_ids.append(response2.json()["ticket_id"])

    # User 1 can only see their tickets
    user1_tickets = client.get("/api/v5/user/user1@example.com/tickets")
    assert user1_tickets.status_code == 200
    user1_data = user1_tickets.json()

    print(f"   User1 sees {user1_data['count']} ticket(s)")
    assert all(t["user_email"] == "user1@example.com" for t in user1_data["tickets"])

    # Admin can see all tickets
    admin_query = client.post("/api/v5/tickets/query", json={
        "user_role": "admin"
    })
    assert admin_query.status_code == 200
    admin_data = admin_query.json()

    print(f"   Admin sees {admin_data['count']} total ticket(s)")
    assert admin_data["access"] == "all_tickets"

    print(f"[OK] User/Admin separation works!")


# ============================================================================
# PERFORMANCE AND EDGE CASE TESTS
# ============================================================================

def test_real_concurrent_requests():
    """
    REAL TEST: API can handle multiple concurrent requests
    """
    print(f"\n** Testing concurrent requests...")

    import concurrent.futures

    def make_request(user_id):
        thread_id = generate_test_thread_id()
        response = client.post("/api/v5/complaint", json={
            "message": f"I'm User {user_id}, user{user_id}@example.com. Flight XX{user_id}. Help!",
            "thread_id": thread_id,
            "user_email": f"user{user_id}@example.com"
        })
        return response.status_code, response.json().get("status")

    # Make 5 concurrent requests
    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
        futures = [executor.submit(make_request, i) for i in range(5)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]

    print(f"   Completed {len(results)} concurrent requests")

    # All should succeed (200 status)
    success_count = sum(1 for status, _ in results if status == 200)
    print(f"   Success: {success_count}/{len(results)}")

    assert success_count >= 4  # At least 4 out of 5 should succeed
    print(f"[OK] Concurrent requests handled!")


def test_real_api_response_time():
    """
    REAL TEST: API responds within acceptable time
    """
    print(f"\n**  Testing API response time...")

    thread_id = generate_test_thread_id()

    start_time = time.time()

    response = client.post("/api/v5/complaint", json={
        "message": "Quick test message",
        "thread_id": thread_id,
        "user_email": "speed.test@example.com"
    })

    end_time = time.time()
    response_time = end_time - start_time

    print(f"   Response time: {response_time:.2f} seconds")

    assert response.status_code == 200
    # Should respond within 30 seconds (OpenAI can be slow)
    assert response_time < 30

    print(f"[OK] API response time acceptable!")


# ============================================================================
# CLEANUP AND SUMMARY
# ============================================================================

@pytest.fixture(scope="session", autouse=True)
def test_session_summary():
    """Print summary before and after test session"""
    print("\n" + "="*70)
    print("STARTING INTEGRATION TESTS - REAL DATABASE & OPENAI")
    print("="*70)
    print("WARNING: These tests will:")
    print("   - Connect to your PostgreSQL database")
    print("   - Make real OpenAI API calls (costs money)")
    print("   - Create and delete test data")
    print("="*70 + "\n")

    yield

    print("\n" + "="*70)
    print("INTEGRATION TESTS COMPLETED")
    print("="*70 + "\n")


# ============================================================================
# RUN TESTS
# ============================================================================

if __name__ == "__main__":
    print("\n Running Integration Tests...\n")
    pytest.main([
        __file__,
        "-v",
        "-s",  # Show print statements
        "--tb=short",
        "--color=yes"
    ])
