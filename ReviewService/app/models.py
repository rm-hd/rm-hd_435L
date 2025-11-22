import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import relationship

from app.database import Base
from sqlalchemy import Column, String, DateTime, Integer, Boolean,ForeignKey


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, index=True)
    username = Column(String, index=True,nullable=False)
    email = Column(String, unique=True, index=True,nullable=False)
    password_hash = Column(String,nullable=False)
    full_name = Column(String,nullable=False)
    role=Column(String,default="regular_user")
    is_active=Column(Boolean,default=True)
    created_at = Column(DateTime,default=datetime.now(timezone.utc))
    updated_at = Column(DateTime,default=datetime.now(timezone.utc),onupdate=datetime.now(timezone.utc))
    last_login = Column(DateTime,default=datetime.now(timezone.utc))
    
    
    bookings = relationship("Booking", back_populates="user")
    
    reviews = relationship("Review", back_populates="user")
    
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
        

class Room(Base):    
    __tablename__ = "rooms"

    id = Column(String, primary_key=True, index=True)
    name = Column(String,nullable=False)
    capacity = Column(Integer,nullable=False)
    location = Column(String)
    is_available = Column(Boolean,default=True)


    bookings = relationship("Booking", back_populates="room")
    room_equipment = relationship("RoomEquipment", back_populates="room",cascade="all, delete-orphan")
    reviews = relationship("Review", back_populates="room")

    def __init__(self,name,capacity,location,is_available=True):
        super().__init__()
        self.id=str(uuid.uuid4())
        self.name = name
        self.capacity = capacity
        self.location = location
        self.is_available = is_available
    
    
    
    
    
    
    

class Review(Base):    
    __tablename__ = "reviews"

    id = Column(String, primary_key=True, index=True)
    room_id = Column(String, ForeignKey("rooms.id"))
    user_id = Column(String, ForeignKey("users.id"))
    rating = Column(Integer,nullable=False)
    comment = Column(String)
    is_flagged = Column(Boolean, default=False)
    flagged_reason = Column(String, nullable=True)
    created_at = Column(DateTime,default=datetime.now(timezone.utc))
    updated_at = Column(DateTime,default=datetime.now(timezone.utc),onupdate=datetime.now(timezone.utc))
    
    user = relationship("User", back_populates="reviews")
    room = relationship("Room", back_populates="reviews")
    
    def __init__(self, room_id: str, user_id: str, rating: int, comment: str):
        super().__init__()
        self.id = str(uuid.uuid4())
        self.room_id = room_id
        self.user_id = user_id
        self.rating = rating
        self.comment = comment
        self.is_flagged = False
        self.created_at = datetime.now(timezone.utc)
        self.updated_at = datetime.now(timezone.utc)
    
    