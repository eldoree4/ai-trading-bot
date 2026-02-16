#!/usr/bin/env python
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent))

from alembic.config import Config
from alembic import command
from app.config import settings

alembic_cfg = Config("alembic.ini")
alembic_cfg.set_main_option("sqlalchemy.url", str(settings.DATABASE_URL))
command.upgrade(alembic_cfg, "head")
print("Database migrated.")
