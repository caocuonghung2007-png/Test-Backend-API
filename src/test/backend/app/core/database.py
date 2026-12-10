from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from test.backend.app.core.config import setting

engine = create_engine(setting.POSTGRESQL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()