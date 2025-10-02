# Airline Complaint Management System

AI-powered airline complaint processing system with automated ticket creation, priority assignment, and multi-turn conversation support.

## 🚀 Features

- **AI-Powered Analysis**: Uses OpenAI to analyze complaints and extract information
- **Automatic Categorization**: Classifies complaints into categories (Lost Baggage, Safety Concern, etc.)
- **Smart Priority Assignment**: Assigns priority based on complaint type (Critical, High, Medium, Low)
- **Multi-Turn Conversations**: AI remembers context and asks clarifying questions
- **Database Persistence**: PostgreSQL storage for tickets and conversation history
- **Role-Based Access**: Separate views for users and administrators
- **SLA Management**: Automatic SLA deadline calculation based on priority
- **RESTful API**: FastAPI-based endpoints for all operations

## 📋 Prerequisites

- Python 3.10+
- PostgreSQL 12+
- OpenAI API Key

## 🔧 Installation

### 1. Clone and Setup Virtual Environment

```bash
cd mini_POC_1

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Mac/Linux:
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Create a `.env` file in the project root:

```env
# Database Configuration
DATABASE_URL=postgresql://postgres:yourpassword@localhost:5432/airline_complaints

# OpenAI Configuration
OPENAI_API_KEY=sk-proj-your-api-key-here
OPENAI_MODEL=gpt-4.1-mini
MODEL_TEMPERATURE=0.1

# API Configuration
API_HOST=0.0.0.0
API_PORT=8003

# Environment
ENVIRONMENT=development

# Logging
LOG_LEVEL=INFO
```

### 4. Initialize Database

```bash
python init_db.py
```

This will:
- Create the PostgreSQL database if it doesn't exist
- Create all required tables (tickets, conversation_history, analytics)
- Verify the database connection

## 🏃 Running the Application

### Start the API Server

```bash
python -m uvicorn api:app --reload --host 0.0.0.0 --port 8003
```

The API will be available at:
- **API**: http://localhost:8003
- **Interactive Docs**: http://localhost:8003/docs
- **Alternative Docs**: http://localhost:8003/redoc

## 📡 API Endpoints

### Complaint Processing

**POST /api/v5/complaint**
```json
{
  "message": "Hi, I'm John Doe, john@example.com. My luggage was lost on flight AA123.",
  "thread_id": "optional-thread-id",
  "user_email": "john@example.com",
  "user_role": "user"
}
```

Response:
```json
{
  "ticket_id": "TCK-20251001-ABC123",
  "thread_id": "thread_xyz",
  "category": "lost_baggage",
  "priority": "high",
  "sla_hours": 6,
  "department": "priority_support",
  "response_message": "Dear John Doe, your complaint has been registered...",
  "status": "ticket_created"
}
```

### Ticket Management

- **GET /api/v5/tickets** - Get all tickets
- **GET /api/v5/user/{email}/tickets** - Get user's tickets
- **GET /api/v5/user/{email}/threads** - Get user's conversation threads
- **GET /api/v5/thread/{thread_id}/history** - Get conversation history

### Admin Operations

- **POST /api/v5/tickets/query** - Query tickets (role-based)
- **GET /api/v5/admin/dashboard?admin_key=admin_secret_key** - Admin dashboard
- **DELETE /api/v5/tickets/clear** - Clear all tickets (testing)
- **DELETE /api/v5/database/clear-all** - Complete database reset

### System

- **GET /api/v5/health** - Health check
- **GET /** - API information

## 🧪 Testing

### Unit Tests (Mocked - Fast)

```bash
# Run all unit tests
python -m pytest test_api.py -v

# Run specific test
python -m pytest test_api.py::test_complete_complaint_creates_ticket -v

# With coverage
python -m pytest test_api.py -v --cov=api
```

**23 test scenarios** covering:
- API endpoints
- Request validation
- Error handling
- Business logic
- Role-based access

**Runtime:** ~1 second | **Cost:** Free

### Integration Tests (Real - Comprehensive)

```bash
# Run all integration tests (uses real DB + OpenAI)
python -m pytest test_integration.py -v -s

# Run specific test
python -m pytest test_integration.py::test_real_complete_complaint_with_openai -v -s
```

**10 test scenarios** covering:
- Real OpenAI API integration
- Real PostgreSQL operations
- End-to-end workflows
- Multi-turn conversations
- Concurrent requests
- Performance testing

**Runtime:** ~30-60 seconds | **Cost:** ~$0.05 per run

See [TEST_RESULTS.md](TEST_RESULTS.md) for detailed test results.

## 📊 Priority & SLA System

| Category | Priority | SLA | Department |
|----------|----------|-----|------------|
| Safety Concern | CRITICAL | 1 hour | Emergency Response |
| Medical Emergency | CRITICAL | 1 hour | Emergency Response |
| Lost Baggage | HIGH | 6 hours | Priority Support |
| Flight Cancellation | HIGH | 6 hours | Priority Support |
| Damaged Baggage | MEDIUM | 24 hours | Customer Service |
| Flight Delay | MEDIUM | 24 hours | Customer Service |
| Refund Request | MEDIUM | 24 hours | Refunds |
| General Inquiry | LOW | 72 hours | General Support |

## 🗄️ Database Schema

### Tickets Table
```sql
- ticket_id (VARCHAR, unique)
- thread_id (VARCHAR, unique)
- user_email (VARCHAR)
- passenger_name, passenger_email, passenger_phone
- flight_number, booking_reference
- original_complaint (TEXT)
- category, sentiment, priority
- assigned_team, sla_deadline
- status, created_at, updated_at
```

### Conversation History Table
```sql
- id (INTEGER)
- thread_id (VARCHAR)
- role (VARCHAR) -- 'user' or 'assistant'
- content (TEXT)
- timestamp (DATETIME)
- message_type (VARCHAR)
```

## 🎯 Use Cases

### Complete Complaint (Single Turn)
```
User: "Hi, I'm Sarah, sarah@email.com. My luggage was lost on flight BA123."
AI: Creates ticket immediately with all information
```

### Incomplete Complaint (Multi-Turn)
```
User: "My luggage was lost!"
AI: "To process your complaint, I'll need your name and email..."
User: "I'm John, john@email.com"
AI: "What was your flight number?"
User: "Flight AA456"
AI: Creates ticket with collected information
```

### Safety Escalation
```
User: "URGENT - broken overhead bin almost fell!"
AI: Categorizes as CRITICAL, assigns 1-hour SLA
```

## 📁 Project Structure

```
mini_POC_1/
├── api.py                              # Main FastAPI application
├── init_db.py                          # Database initialization
├── requirements.txt                    # Python dependencies
├── .env                                # Environment configuration
│
├── src/
│   ├── database_with_checkpointing.py  # Database manager
│   ├── trustcall_processor.py          # AI complaint processor
│   └── models_orm.py                   # SQLAlchemy ORM models
│
├── test_api.py                         # Unit tests (mocked)
├── test_integration.py                 # Integration tests (real)
│
├── README.md                           # This file
├── TESTING_README.md                   # Testing guide
├── TEST_RESULTS.md                     # Test results
└── TEST_SUMMARY.md                     # Test summary
```

## 🔐 Security

- Environment variables for sensitive data
- Role-based access control (user/admin)
- User data isolation
- Admin key required for dashboard
- SQL injection protection via ORM
- Input validation with Pydantic

## 🚀 Deployment

### Production Checklist

1. ✅ Set strong admin key in production
2. ✅ Use production PostgreSQL database
3. ✅ Set `ENVIRONMENT=production` in `.env`
4. ✅ Configure proper CORS origins
5. ✅ Use HTTPS in production
6. ✅ Set up monitoring for OpenAI API costs
7. ✅ Configure logging to file/service
8. ✅ Set up database backups

### Docker Deployment (Example)

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8003"]
```

### Environment Variables for Production

```env
DATABASE_URL=postgresql://user:pass@prod-db:5432/airline_complaints
OPENAI_API_KEY=sk-proj-production-key
ENVIRONMENT=production
LOG_LEVEL=WARNING
```

## 📈 Performance

- **API Response Time**: ~1.6 seconds (with OpenAI call)
- **Database Query Time**: <100ms
- **Concurrent Requests**: Handles 5+ simultaneous requests
- **OpenAI Cost**: ~$0.001-0.01 per complaint processed

## 🐛 Troubleshooting

### Database Connection Issues
```bash
# Check PostgreSQL is running
pg_isready

# Test connection
python -c "from src.database_with_checkpointing import DatabaseWithCheckpointing; db = DatabaseWithCheckpointing()"
```

### OpenAI API Issues
```bash
# Verify API key
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print('Key loaded' if os.getenv('OPENAI_API_KEY') else 'Key missing')"
```

### Port Already in Use
```bash
# Windows - find and kill process on port 8003
netstat -ano | findstr :8003
taskkill /PID <PID> /F

# Mac/Linux
lsof -ti:8003 | xargs kill -9
```

## 📝 License

MIT License - See LICENSE file for details

## 👥 Support

For issues and questions:
- Check the documentation in `docs/` folder
- Review test examples in `test_integration.py`
- See API docs at http://localhost:8003/docs

## 🎉 Quick Start Example

```bash
# 1. Install
pip install -r requirements.txt

# 2. Configure
cp .env.example .env  # Edit with your credentials

# 3. Initialize
python init_db.py

# 4. Run
python -m uvicorn api:app --reload --port 8003

# 5. Test
curl -X POST http://localhost:8003/api/v5/complaint \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Hi, I am John Doe, john@example.com. My luggage was lost on flight AA123.",
    "user_email": "john@example.com"
  }'
```

## 🔄 Updates & Maintenance

- Regular OpenAI model updates recommended
- Monitor database size and performance
- Review and update SLA thresholds as needed
- Update dependencies for security patches
- Run integration tests before major deployments

---

**Built with FastAPI, PostgreSQL, OpenAI, and LangChain** 🚀
