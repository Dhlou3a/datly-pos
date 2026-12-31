import sqlite3
import os
from database import DB_NAME

def reset_database():
    """Completely reset the database - use with caution!"""
    print("=" * 60)
    print("DATABASE RESET TOOL")
    print("=" * 60)
    print("WARNING: This will DELETE ALL DATA!")
    print("Type 'DELETE EVERYTHING' to confirm")
    
    confirmation = input("Confirmation: ")
    
    if confirmation != "DELETE EVERYTHING":
        print("Reset cancelled.")
        return
    
    print("FORCE RESETTING DATABASE...")
    
    # First try to close any connections
    try:
        conn = sqlite3.connect(DB_NAME)
        conn.close()
    except:
        pass
    
    # Try to delete the file
    try:
        if os.path.exists(DB_NAME):
            os.remove(DB_NAME)
            print("✅ Database deleted successfully!")
        else:
            print("ℹ️ Database file doesn't exist, creating new one...")
    except PermissionError:
        print("❌ Cannot delete database - make sure the application is closed!")
        print("Please close your application and try again.")
        return
    except Exception as e:
        print(f"❌ Error deleting database: {e}")
        return
    
    # Initialize new database
    try:
        from database import init_db
        init_db()
        print("✅ New database created successfully!")
        print("Default login: admin / admin")
    except Exception as e:
        print(f"❌ Error creating new database: {e}")

if __name__ == "__main__":
    reset_database()