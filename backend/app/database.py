import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import StaticPool

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
URL = os.getenv("DATABASE_URL", "sqlite:///./twiggy.db")
if URL.startswith("postgres://"): URL = URL.replace("postgres://", "postgresql+psycopg://", 1)
if URL.startswith("postgresql://"): URL = URL.replace("postgresql://", "postgresql+psycopg://", 1)
kwargs = {"pool_pre_ping": True}
if URL.startswith("sqlite"):
    kwargs["connect_args"] = {"check_same_thread": False, "timeout": 30}
    if ":memory:" in URL: kwargs["poolclass"] = StaticPool
engine = create_engine(URL, **kwargs)
if URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def sqlite_settings(dbapi, _):
        cur = dbapi.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA busy_timeout=30000")
        cur.close()
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
class Base(DeclarativeBase): pass
