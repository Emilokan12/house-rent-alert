from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

# DATABASE SETUP
Base = declarative_base()
engine = create_engine("sqlite:///rentals.db")
Session = sessionmaker(bind=engine)

