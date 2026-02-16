#!/usr/bin/env python
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from models.database import SessionLocal
from models.user import User
from core.security import get_password_hash
import getpass

db = SessionLocal()
email = input("Admin email: ")
password = getpass.getpass("Password: ")
full_name = input("Full name: ")

user = User(
    email=email,
    hashed_password=get_password_hash(password),
    full_name=full_name,
    is_active=True,
)
db.add(user)
db.commit()
print(f"Admin user {email} created.")
db.close()
