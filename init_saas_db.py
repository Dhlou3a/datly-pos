import sys
import os

# Add the backend_server directory to the path so we can import app and models
sys.path.append(os.path.join(os.getcwd(), 'backend_server'))

from app import app, db
from models import ClientLicense, DailySalesStat, AdminUser, ClientActivity, ClientBackup, ClientConfig

with app.app_context():
    db.create_all()
    print("✅ All tables created successfully in saas_master.db")
