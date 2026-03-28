import os
from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class Detection(Base):
    __tablename__ = "detections"
    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, index=True)
    species = Column(String, index=True)
    confidence = Column(Float)
    timestamp = Column(DateTime, default=datetime.utcnow)
    latitude = Column(Float)
    longitude = Column(Float)
    battery_pct = Column(Integer)
    temp_c = Column(Integer)

    __table_args__ = (
        UniqueConstraint('device_id', 'timestamp', 'species', name='uix_detection'),
    )

class Device(Base):
    __tablename__ = "devices"
    id = Column(String, primary_key=True, index=True)
    site_name = Column(String)
    lat = Column(Float)
    lng = Column(Float)
    last_seen = Column(DateTime, default=datetime.utcnow)
    battery_pct = Column(Integer)
