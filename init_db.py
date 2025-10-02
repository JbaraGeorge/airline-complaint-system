"""
Initialize the PostgreSQL database for the airline complaint system
Run this script to create the database and tables
"""
import os
import sys
from dotenv import load_dotenv
import psycopg2
from psycopg2 import sql
from sqlalchemy import create_engine
from src.models_orm import Base
from src.database_with_checkpointing import DatabaseWithCheckpointing
from urllib.parse import unquote

# Load environment variables
load_dotenv()


def create_database_if_not_exists():
    """Create the database if it doesn't exist"""
    # Parse the DATABASE_URL to get connection details
    db_url = os.getenv('DATABASE_URL', 'postgresql://postgres:password@localhost:5432/airline_complaints')

    # Extract components
    parts = db_url.replace('postgresql://', '').split('@')
    user_pass = parts[0].split(':')
    host_db = parts[1].split('/')
    host_port = host_db[0].split(':')

    username = user_pass[0]
    password = unquote(user_pass[1]) if len(user_pass) > 1 else ''  # URL-decode password
    host = host_port[0]
    port = host_port[1] if len(host_port) > 1 else '5432'
    database = host_db[1]

    print(f"Connecting to PostgreSQL server at {host}:{port}...")

    try:
        # Connect to PostgreSQL server (not to a specific database)
        conn = psycopg2.connect(
            host=host,
            port=port,
            user=username,
            password=password,
            database='postgres'  # Connect to default database
        )
        conn.autocommit = True
        cursor = conn.cursor()

        # Check if database exists
        cursor.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (database,)
        )
        exists = cursor.fetchone()

        if not exists:
            # Create database
            cursor.execute(sql.SQL("CREATE DATABASE {}").format(
                sql.Identifier(database)
            ))
            print(f"[SUCCESS] Database '{database}' created successfully!")
        else:
            print(f"[INFO] Database '{database}' already exists.")

        cursor.close()
        conn.close()

        return True

    except psycopg2.Error as e:
        print(f"[ERROR] Error connecting to PostgreSQL: {e}")
        print("\nMake sure:")
        print("1. PostgreSQL is installed and running")
        print("2. The credentials in .env are correct")
        print("3. PostgreSQL is accepting connections")
        print("\nYou may need to:")
        print("- Update the password in .env file")
        print("- Or create the database manually")
        return False


def init_tables():
    """Initialize all tables using SQLAlchemy"""
    try:
        print("\nInitializing database tables...")
        db_manager = DatabaseWithCheckpointing()
        print("[SUCCESS] All tables created successfully!")

        # Test the connection
        session = db_manager.SessionLocal()
        try:
            # Get table counts
            from src.models_orm import Ticket, ConversationHistory

            ticket_count = session.query(Ticket).count()
            conv_count = session.query(ConversationHistory).count()

            print(f"\n[DATABASE STATUS]")
            print(f"  - Tickets: {ticket_count}")
            print(f"  - Conversations: {conv_count}")
            print(f"  - Database: Connected [OK]")
        finally:
            session.close()

        return True

    except Exception as e:
        print(f"[ERROR] Error initializing tables: {e}")
        return False


def main():
    """Main initialization function"""
    print("=" * 60)
    print(" AIRLINE COMPLAINT SYSTEM - Database Initialization")
    print("=" * 60)

    # Step 1: Create database if needed
    if not create_database_if_not_exists():
        print("\n[WARNING] Failed to create database. Please check your PostgreSQL installation.")
        print("\nTrying to use cloud database instead...")

        # Try using the cloud database from Project 1
        cloud_url = 'postgresql://airline_complaints_db_user:YYpnKZXHOj1CRi3UZiNb4E7628U11o2M@dpg-d2omq5q4d50c73a4m56g-a.oregon-postgres.render.com/airline_complaints_db'
        os.environ['DATABASE_URL'] = cloud_url
        print("[INFO] Switched to cloud database")

    # Step 2: Initialize tables
    if not init_tables():
        print("\n[WARNING] Failed to initialize tables.")
        sys.exit(1)

    print("\n[SUCCESS] Database initialization complete!")
    print("\nYou can now run the application:")
    print("  python main.py")
    print("\nOr run tests:")
    print("  python main.py --test")
    print("=" * 60)


if __name__ == "__main__":
    main()