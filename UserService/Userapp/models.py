import uuid
from datetime import datetime, timezone
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from Userapp.database import Base
from sqlalchemy import Column, String, DateTime, Boolean, ForeignKey, Integer


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True, default=lambda: str(uuid.uuid4()))
    username = Column(String, index=True, nullable=False, unique=True)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(String, default="regular_user")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_login = Column(DateTime, nullable=True)
    
    bookings = relationship("Booking", back_populates="user")
    
    
    def __init__(self,username,email,password_hash,full_name):
        super().__init__()
        self.id=str(uuid.uuid4())
        self.username = username
        self.email = email
        self.password_hash = password_hash
        self.full_name = full_name
        self.created_at = datetime.now(timezone.utc)
        self.updated_at = datetime.now(timezone.utc)
        self.is_active = True
        self.last_login = datetime.now(timezone.utc)
        self.role="regular_user"
        

    
class Booking(Base):    
    __tablename__ = "bookings"

    id = Column(String, primary_key=True, index=True)
    user_id = Column(String, ForeignKey("users.id"))
    room_id = Column(String, ForeignKey("rooms.id"))
    booking_date = Column(DateTime)
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    status = Column(String,default="pending")
    purpose= Column(String)
    created_at = Column(DateTime,default=datetime.now(timezone.utc))
    
    user=relationship("User", back_populates="bookings")
    room=relationship("Room", back_populates="bookings")
    
    def __init__ (self,user_id,room_id,booking_date,start_time,end_time,purpose,status="pending"):
        super().__init__()
        self.id=str(uuid.uuid4())
        self.user_id = user_id
        self.room_id = room_id
        self.booking_date = booking_date
        self.start_time = start_time
        self.end_time = end_time
        self.purpose = purpose
        self.status = status
        self.created_at = datetime.now(timezone.utc)


class Room(Base):
    __tablename__ = "rooms"

    id = Column(String, primary_key=True, index=True)
    name = Column(String,nullable=False)
    capacity = Column(Integer,nullable=False)
    location = Column(String)
    is_available = Column(Boolean,default=True)


    bookings = relationship("Booking", back_populates="room")

    def __init__(self,name,capacity,location,is_available=True):
        super().__init__()
        self.id=str(uuid.uuid4())
        self.name = name
        self.capacity = capacity
        self.location = location
        self.is_available = is_available    