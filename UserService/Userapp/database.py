import os
from typing import Generator

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

load_dotenv()

db_URL = os.getenv("DATABASE_URL")


engine=create_engine(db_URL,
                     pool_pre_ping=True,
                     pool_size=10,
                     max_overflow=20
                     )

SessionLocal = sessionmaker(engine, expire_on_commit=False)


Base=declarative_base()


def get_db() -> Generator[Session,None, None]:
    db=  SessionLocal()
    try:
        yield db
    except Exception as e :
     db.rollback()
     raise 
    finally:
         db.close()








