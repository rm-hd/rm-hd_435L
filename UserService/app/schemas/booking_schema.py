from datetime import datetime, time, date
from typing import List

from pydantic import BaseModel, field_validator



class BookingResponse(BaseModel):    
    id: str
    room_name: str
    booking_date: date
    start_time: time
    end_time: time
    status: str
    purpose: str
    created_at: datetime


class BookingResponseWithUser(BookingResponse):
    user_name: str
class BookingResponseList(BaseModel):    
    bookings: List[BookingResponse]


class BookingAvailabilityResponse(BaseModel):
    room_id: int
    booking_date: date
    start_time: time
    end_time: time
    available: bool
    conflicts: List[BookingResponse]    