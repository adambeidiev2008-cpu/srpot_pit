from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_engine(
    "postgresql+psycopg2://postgres:admin@localhost:5432/postgres",
    echo=True,
    pool_size=10,
    max_overflow=10
)

Session = sessionmaker(bind=engine)

Base = declarative_base()