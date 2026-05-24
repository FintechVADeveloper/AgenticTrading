"""Database setup and ORM models."""

from datetime import datetime

from geoalchemy2 import Geometry
from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from config import DATABASE_URL, DATABASE_URL_SYNC


class Base(DeclarativeBase):
    pass


class EvacuationZone(Base):
    __tablename__ = "evacuation_zones"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    level = Column(String, default="advisory")
    population = Column(Integer, default=0)
    status = Column(String, default="active")
    geom = Column(Geometry("POLYGON", srid=4326))


class Shelter(Base):
    __tablename__ = "shelters"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    capacity = Column(Integer, default=0)
    occupancy = Column(Integer, default=0)
    accessibility = Column(Boolean, default=True)
    status = Column(String, default="available")
    geom = Column(Geometry("POINT", srid=4326))


class Facility(Base):
    __tablename__ = "facilities"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    type = Column(String, default="other")
    status = Column(String, default="operational")
    geom = Column(Geometry("POINT", srid=4326))


class HazardEvent(Base):
    __tablename__ = "hazard_events"

    id = Column(String, primary_key=True)
    type = Column(String, nullable=False)
    severity = Column(Integer, default=1)
    timestamp = Column(DateTime, nullable=True)
    description = Column(Text, default="")
    geom = Column(Geometry("POINT", srid=4326))


class RoadSegment(Base):
    __tablename__ = "road_segments"

    id = Column(String, primary_key=True)
    name = Column(String, default="")
    closed = Column(Boolean, default=False)
    geom = Column(Geometry("LINESTRING", srid=4326))


class Asset(Base):
    __tablename__ = "assets"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    type = Column(String, default="supply")
    category = Column(String, default="general")
    facility_id = Column(String, nullable=True)
    status = Column(String, default="available")
    quantity = Column(Integer, default=1)


class Scenario(Base):
    __tablename__ = "scenarios"

    id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(Text, default="")
    is_baseline = Column(Boolean, default=False)
    data = Column(JSON, default=dict)
    kpis = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

sync_engine = create_engine(DATABASE_URL_SYNC, echo=False)
SyncSession = sessionmaker(sync_engine)


async def get_db():
    async with async_session() as session:
        yield session


def init_db_sync():
    Base.metadata.create_all(sync_engine)
