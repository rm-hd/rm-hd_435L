from datetime import datetime, time, date
from typing import List

from pydantic import BaseModel, field_validator

class BookingRequest(BaseModel):
    room_id: str
    start_time: time
    end_time: time
    booking_date: date
    purpose: str
    status: str
      
    @field_validator('start_time',"end_time","end_time")
    @classmethod
    def validate_check_in_date(cls, value):
        try:
            datetime.strptime(value, '%Y-%m-%d')
        except ValueError:
            raise ValueError('check_in_date must be in YYYY-MM-DD format')
        return value
  


class BookingAvailabilityRequest(BaseModel):
    room_id: int
    booking_date: date
    start_time: time
    end_time: time


    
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