from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import get_settings

Base = declarative_base()
def make_engine(path: str | None = None):
    db_path = path or get_settings().database_path
    if db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return create_engine(f"sqlite:///{db_path}" if db_path != ":memory:" else "sqlite://", connect_args={"check_same_thread": False})

engine = make_engine()
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
