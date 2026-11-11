from pydantic import BaseModel, ConfigDict
from sqlalchemy import Integer, Float, String, Boolean, DateTime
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
    location :  Mapped[float | None] = mapped_column(String(200), nullable= True)
    bedrooms : Mapped[int | None] = mapped_column(Integer, nullable=True)
    source : Mapped[str | None] = mapped_column(String(50), nullable=True)
    notified : Mapped[bool] = mapped_column(Boolean, default= False)
    created_at : Mapped[datetime] = mapped_column(DateTime, default=lambda:datetime.now(timezone.utc))

class CriteriaIn(BaseModel):

    max_price: float | None = None
    min_bedrooms: int | None = None
    locations: str = ""


class Criteria(Base):
    __tablename__ = "criteria"

    id: Mapped[int] = mapped_column(primary_key=True)
    max_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    min_bedrooms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    locations: Mapped[str] = mapped_column(String(300), default="")

Base.metadata.create_all(engine)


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


def get_unnotified() -> list[Property]:
    with Session() as session:
        return session.query(Property).filter_by(notified=False).all()

def mark_notified(prop_id: int) -> None:
    with Session() as session:
        session.query(Property).filter_by(id=prop_id).update({"notified" : True})
        session.commit()

def get_all() -> list[Property]:
    with Session() as session:
        return session.query(Property).order_by(Property.created_at.desc()).all()

DEFAULT_CRITERIA = {"max_price": None, "min_bedrooms": None, "locations": []}


def save_criteria(data: CriteriaIn) -> None:
    with Session() as session:
        row = session.get(Criteria, 1)      # always row id 1 (single user)
        if row is None:
            row = Criteria(id=1)
            session.add(row)
        row.max_price = data.max_price
        row.min_bedrooms = data.min_bedrooms
        row.locations = data.locations
        session.commit()


def get_criteria() -> dict:
    with Session() as session:
        row = session.get(Criteria, 1)
        if row is None:
            return dict(DEFAULT_CRITERIA)
        return {
            "max_price": row.max_price,
            "min_bedrooms": row.min_bedrooms,
            "locations": [l.strip() for l in row.locations.split(",") if l.strip()],
        }