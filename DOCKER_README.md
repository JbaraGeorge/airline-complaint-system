# 🐳 Docker Setup Guide - Airline Complaint System

## What is Docker?

Docker packages your application and all its dependencies into **containers** - isolated environments that run consistently anywhere (your laptop, colleague's machine, production server).

**Benefits:**
- ✅ No manual PostgreSQL installation
- ✅ No Python environment conflicts
- ✅ One command to run everything
- ✅ Works exactly the same on any machine
- ✅ Easy cleanup (no leftover files)

---

## 📋 Prerequisites

### 1. Install Docker Desktop

**Windows / Mac:**
- Download from: https://www.docker.com/products/docker-desktop
- Install and start Docker Desktop
- Ensure it's running (look for whale icon in taskbar)

**Linux:**
```bash
sudo apt-get update
sudo apt-get install docker.io docker-compose
sudo systemctl start docker
```

### 2. Verify Installation

```bash
# Check Docker version
docker --version

# Check Docker Compose version
docker-compose --version
```

You should see versions like:
```
Docker version 24.0.x
Docker Compose version 2.x.x
```

---

## 🚀 Quick Start (3 Steps)

### Step 1: Ensure .env File Exists

Your `.env` file should already exist with your OpenAI API key. If not:

```bash
cp .env.example .env
```

Then edit `.env` and add your `OPENAI_API_KEY`.

### Step 2: Start Everything

```bash
# Navigate to project directory
cd mini_POC_1

# Start all services (PostgreSQL + API)
docker-compose up
```

**What happens:**
1. Downloads PostgreSQL image (first time only)
2. Builds your API container
3. Starts PostgreSQL
4. Waits for PostgreSQL to be ready
5. Runs `init_db.py` (creates database + tables)
6. Starts your API on port 8003

### Step 3: Access the API

- **API:** http://localhost:8003
- **Documentation:** http://localhost:8003/docs
- **Health Check:** http://localhost:8003/api/v5/health

---

## 📦 Docker Files Explained

| File | Purpose |
|------|---------|
| `Dockerfile` | Recipe to build API container |
| `docker-compose.yml` | Orchestrates PostgreSQL + API |
| `.dockerignore` | Files to exclude from container |
| `entrypoint.sh` | Startup script (waits for DB, runs init) |
| `.env` | Your environment variables (API keys) |

---

## 🎮 Common Commands

### Start Services

```bash
# Start and view logs (foreground)
docker-compose up

# Start in background (detached mode)
docker-compose up -d

# View logs
docker-compose logs -f

# View logs for specific service
docker-compose logs -f api
docker-compose logs -f db
```

### Stop Services

```bash
# Stop services (keeps data)
docker-compose down

# Stop and remove volumes (deletes database data!)
docker-compose down -v
```

### Rebuild After Code Changes

```bash
# Rebuild and restart
docker-compose up --build

# Or force rebuild
docker-compose build --no-cache
docker-compose up
```

### Access Container Shell

```bash
# Access API container
docker-compose exec api bash

# Access PostgreSQL container
docker-compose exec db psql -U postgres

# Run commands in API container
docker-compose exec api python init_db.py
```

---

## 🔍 Useful Docker Commands

### Check Running Containers

```bash
# List running containers
docker ps

# List all containers (including stopped)
docker ps -a
```

### Check Images

```bash
# List downloaded images
docker images
```

### Clean Up

```bash
# Remove stopped containers
docker-compose rm

# Remove unused images
docker image prune

# Remove everything (dangerous!)
docker system prune -a
```

---

## 🌐 Networking Explained

### Key Difference: localhost vs db

**Local Development:**
```env
DATABASE_URL=postgresql://postgres:134679@localhost:5432/airline_complaints
```

**Docker:**
```env
DATABASE_URL=postgresql://postgres:134679@db:5432/airline_complaints
```

**Why?**
- In Docker, services communicate via **service names** (not `localhost`)
- `db` is the name of the PostgreSQL service in `docker-compose.yml`
- Docker creates a network where `api` can reach `db` by name

**Your `docker-compose.yml` handles this automatically!** No need to change your `.env`.

---

## 📊 What's Running?

After `docker-compose up`, you have:

### 1. PostgreSQL Container
- **Name:** `airline_complaints_db`
- **Port:** 5432 (accessible at localhost:5432)
- **Data:** Stored in `postgres_data` volume (persists)
- **User:** postgres
- **Password:** 134679

### 2. API Container
- **Name:** `airline_complaints_api`
- **Port:** 8003 (accessible at localhost:8003)
- **Code:** Your Python application
- **Startup:** Waits for DB → runs init_db.py → starts uvicorn

---

## 🛠️ Troubleshooting

### Problem: Port Already in Use

```
Error: Bind for 0.0.0.0:8003 failed: port is already allocated
```

**Solution:**
```bash
# Windows - find process using port 8003
netstat -ano | findstr :8003
taskkill /PID <PID> /F

# Mac/Linux
lsof -ti:8003 | xargs kill -9

# Or change port in docker-compose.yml
```

### Problem: Database Connection Failed

```
Error: could not translate host name "db" to address
```

**Solution:**
- Ensure `docker-compose up` (not `docker run`)
- Services must be in same compose file
- Check `docker-compose logs db` for database errors

### Problem: Permission Denied on entrypoint.sh

```
Error: permission denied: ./entrypoint.sh
```

**Solution:**
```bash
# Make executable (Windows Git Bash / WSL)
chmod +x entrypoint.sh

# Or rebuild
docker-compose build --no-cache
```

### Problem: API Can't Find Modules

```
ModuleNotFoundError: No module named 'fastapi'
```

**Solution:**
```bash
# Rebuild container
docker-compose build --no-cache
docker-compose up
```

### Problem: Database Data Persists After Down

**This is normal!** The `postgres_data` volume persists.

**To delete all data:**
```bash
docker-compose down -v
```

---

## 🔄 Development Workflow

### Code Changes

1. **Edit code** in your editor
2. **Save file**
3. API auto-reloads (thanks to `--reload` flag)
4. **Test** at http://localhost:8003/docs

### Database Changes

```bash
# Reset database (deletes all data)
docker-compose down -v
docker-compose up

# Or run init_db.py manually
docker-compose exec api python init_db.py
```

---

## 🚀 Production Deployment

### Changes for Production

1. **Remove `--reload` from entrypoint.sh**
   ```bash
   # Change this:
   exec python -m uvicorn api:app --host 0.0.0.0 --port 8003 --reload

   # To this:
   exec python -m uvicorn api:app --host 0.0.0.0 --port 8003
   ```

2. **Change admin key** in `.env`:
   ```env
   ADMIN_SECRET_KEY=super_secure_random_key_here
   ```

3. **Use environment variables** for secrets (don't commit .env):
   ```bash
   docker-compose up -d
   ```

4. **Remove volume mount** for code (line 84 in docker-compose.yml):
   ```yaml
   # Remove this line:
   # - .:/app
   ```

---

## 📈 Monitoring

### View Logs in Real-Time

```bash
# All services
docker-compose logs -f

# Just API
docker-compose logs -f api

# Last 100 lines
docker-compose logs --tail=100
```

### Check Resource Usage

```bash
docker stats
```

---

## ❓ FAQ

**Q: Do I still need PostgreSQL installed locally?**
A: No! Docker runs PostgreSQL in a container.

**Q: Where is my data stored?**
A: In a Docker volume named `postgres_data`. See it with `docker volume ls`.

**Q: Can I access PostgreSQL from outside Docker?**
A: Yes! Use `localhost:5432` with credentials from docker-compose.yml.

**Q: How do I run tests?**
A:
```bash
docker-compose exec api python -m pytest test_api.py -v
docker-compose exec api python -m pytest test_integration.py -v -s
```

**Q: How do I update dependencies?**
A:
1. Update `requirements.txt`
2. Rebuild: `docker-compose up --build`

**Q: Does this work with my existing .env?**
A: Yes! Docker Compose reads your `.env` file automatically.

---

## 🎓 Learning Resources

- **Docker Documentation:** https://docs.docker.com/
- **Docker Compose:** https://docs.docker.com/compose/
- **PostgreSQL Docker Image:** https://hub.docker.com/_/postgres

---

## ✅ Summary

**One Command Setup:**
```bash
docker-compose up
```

**What You Get:**
- ✅ PostgreSQL database (no installation needed)
- ✅ Your API running
- ✅ Database automatically initialized
- ✅ Hot-reload for development
- ✅ Persistent data storage
- ✅ Works exactly the same on any machine

**Clean Up:**
```bash
docker-compose down -v
```

---

**🎉 That's it! You're now running a fully Dockerized application!**
