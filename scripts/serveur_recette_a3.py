"""Serveur de recette isolé ; le répertoire de base est fourni par le lanceur."""
import os
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from alembic import command
from alembic.config import Config
import uvicorn

if __name__ == '__main__':
    cfg=Config(str(ROOT/'alembic.ini'))
    command.upgrade(cfg,'head')
    uvicorn.run('app.main:app',app_dir=str(ROOT/'backend'),host='127.0.0.1',port=int(os.environ['ATELIER_TEST_PORT']),log_level='warning')
