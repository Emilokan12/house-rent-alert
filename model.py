import bcrypt
import secrets
from pydantic import BaseModel, ConfigDict
from sqlalchemy import Integer, Float, String, DateTime, ForeignKey, UniqueConstraint, select
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime, timezone
from database import Base, engine, Session

class PropertyIn(BaseModel):
    model_config = ConfigDict(from_attributes=True)
  
    url: str
    title: str | None = None
    price: float | None = None
    location: str | None = None
    bedrooms: int | None = None
    source: str | None =  None

class Property(Base):
    __tablename__ = "properties"

    id : Mapped[int] = mapped_column(primary_key= True)
    url : Mapped[str] = mapped_column(String(500), unique=True)
    title : Mapped[str | None] = mapped_column(String(200), nullable=True)
    price : Mapped[float | None] = mapped_column(Float,  nullable=True)
    location :  Mapped[str | None] = mapped_column(String(200), nullable= True)
    bedrooms : Mapped[int | None] = mapped_column(Integer, nullable=True)
    source : Mapped[str | None] = mapped_column(String(50), nullable=True)
    created_at : Mapped[datetime] = mapped_column(DateTime, default=lambda:datetime.now(timezone.utc))

class CriteriaIn(BaseModel):
    max_price: float | None = None
    min_bedrooms: int | None = None
    locations: str = ""


class Criteria(Base):
    __tablename__ = "criteria"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    max_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    min_bedrooms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    locations: Mapped[str] = mapped_column(String(300), default="")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    telegram_chat_id: Mapped[str | None] = mapped_column(String(50), nullable=True)
    link_code: Mapped[str | None] = mapped_column(String(50), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (UniqueConstraint("user_id", "property_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    property_id: Mapped[int] = mapped_column(ForeignKey("properties.id"))
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

Base.metadata.create_all(engine)

# save a new property to the database, return None if it already exists
def save_property(data: PropertyIn) -> Property | None:
    with Session() as session:
        existing = session.query(Property).filter_by(url=data.url).first()
        if existing:
            return None
        prop = Property(**data.model_dump())
        session.add(prop)
        session.commit()
        session.refresh(prop)
        return prop

# NOTIFICATION FUNCTIONS
def get_unnotified_for(user_id: int) -> list[Property]:
    with Session() as session:
        user = session.get(User, user_id)
        already_sent = select(Notification.property_id).where(Notification.user_id == user_id)
        return (session.query(Property)
                .filter(Property.id.not_in(already_sent))
                .filter(Property.created_at >= user.created_at)
                .all())


def mark_notified(user_id: int, prop_id: int) -> None:
    with Session() as session:
        session.add(Notification(user_id=user_id, property_id=prop_id))
        session.commit()

def get_all():
    with Session() as session:
        return session.query(Property).order_by(Property.created_at.desc()).all()

# CRITERIA FUNCTIONS
DEFAULT_CRITERIA = {"max_price": None, "min_bedrooms": None, "locations": []}
def save_criteria(user_id: int, data: CriteriaIn) -> None:
    with Session() as session:
        row = session.query(Criteria).filter_by(user_id=user_id).first()
        if row is None:
            row = Criteria(user_id=user_id)
            session.add(row)
        row.max_price = data.max_price
        row.min_bedrooms = data.min_bedrooms
        row.locations = data.locations
        session.commit()


def get_criteria(user_id: int) -> dict:
    with Session() as session:
        row = session.query(Criteria).filter_by(user_id=user_id).first()
        if row is None:
            return dict(DEFAULT_CRITERIA)
        return {
            "max_price": row.max_price,
            "min_bedrooms": row.min_bedrooms,
            "locations": [l.strip() for l in row.locations.split(",") if l.strip()],
        }

# AUTHETICATION FUNCTIONS
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def create_user(email: str, password: str) -> User | None:
    email = email.strip().lower()
    with Session() as session:
        if session.query(User).filter_by(email=email).first():
            return None                     
        user = User(email=email, password_hash=hash_password(password))
        session.add(user)
        session.commit()
        session.refresh(user)
        return user


def authenticate(email: str, password: str) -> User | None:
    with Session() as session:
        user = session.query(User).filter_by(email=email.strip().lower()).first()
        if user and verify_password(password, user.password_hash):
            return user
        return None                       


def get_user(user_id: int) -> User | None:
    with Session() as session:
        return session.get(User, user_id)

# TELEGRAM LINKING FUNCTIONS
def create_link_code(user_id: int) -> str:
    code = secrets.token_urlsafe(8)
    with Session() as session:
        session.query(User).filter_by(id=user_id).update({"link_code": code})
        session.commit()
    return code


def link_telegram(code: str, chat_id) -> User | None:
    with Session() as session:
        user = session.query(User).filter_by(link_code=code).first()
        if user is None:
            return None
        user.telegram_chat_id = str(chat_id)
        user.link_code = None            # one-time use
        session.commit()
        session.refresh(user)
        return user


def get_linked_users() -> list[User]:
    with Session() as session:
        return session.query(User).filter(User.telegram_chat_id.is_not(None)).all()