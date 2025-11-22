from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.dependencies import get_user_id_role
from app.enums import UserRole
from app.models import  Booking
from app.schemas.booking_schema import BookingResponseList, BookingResponse, BookingRequest, \
    BookingAvailabilityResponse, BookingAvailabilityRequest, BookingResponseWithUser


def check_admin_role(user_id_role:dict[str,str]):
    user_id=user_id_role['user_id']
    user_role=user_id_role['role']

    if user_role != UserRole.admin.value or user_id is not None:
        raise HTTPException(status_code=403,detail="Not authorized to delete user")

router = APIRouter(
    prefix="/api/v1/bookings",
    tags=["bookings"],
)


@router.get("/myBookings", response_model=BookingResponseList, status_code=200)
async def get_all_bookings(db: Session = Depends(get_db), user_id_role: dict[str,str] = Depends(get_user_id_role)):

   

    if user_id_role['role'] in [UserRole.user.value, UserRole.manager.value ]:
        raise HTTPException(status_code=403, detail="Only users can create reviews")
    
    bookings = db.query(Booking.user).filter(Booking.user_id==user_id_role['user_id']).all()

    response=[BookingResponse(
        id=booking.id,
        room_name=booking.room.name,
        booking_date=booking.booking_date,
        start_time=booking.start_time,
        end_time=booking.end_time,
        status=booking.status,
        purpose=booking.purpose,
        created_at=booking.created_at
    ) for booking in bookings]


    return BookingResponseList(bookings=response)

@router.post("/create", status_code=201)
async def create_booking(request: BookingRequest,
                         db: Session = Depends(get_db), user_id_role: dict[str,str] = Depends(get_user_id_role)):



    if user_id_role['role'] in [UserRole.user.value, UserRole.manager.value ]:
        raise HTTPException(status_code=403, detail="Only users can create reviews")

    user_id=user_id_role['user_id']  
    

    booking= Booking(user_id= user_id,
                      room_id= request.room_id,
                      booking_date= request.booking_date,
                      start_time= request.start_time,
                      end_time= request.end_time,
                      purpose= request.purpose,
                      status= request.status)


    db.add(booking)
    db.commit()
    
    return None


@router.post("/availability", response_model=BookingAvailabilityResponse, status_code=200)
async def check_room_availability(
        request: BookingAvailabilityRequest,
        db: Session = Depends(get_db),
        _: str = Depends(get_user_id_role)
):
    if request.start_time >= request.end_time:
        raise HTTPException(status_code=400, detail="start_time must be before end_time")

    conflicts = db.query(Booking).filter(
        Booking.room_id == request.room_id,
        Booking.booking_date == request.booking_date,
        Booking.status != "cancelled",
        Booking.start_time < request.end_time,
        Booking.end_time > request.start_time
    ).all()

    return BookingAvailabilityResponse(
        room_id=request.room_id,
        booking_date=request.booking_date,
        start_time=request.start_time,
        end_time=request.end_time,
        available=len(conflicts) == 0,
        conflicts=[
            BookingResponse(
                id=b.id,
                room_name=b.room.name,
                booking_date=b.booking_date,
                start_time=b.start_time,
                end_time=b.end_time,
                status=b.status,
                purpose=b.purpose,
                created_at=b.created_at
            )
            for b in conflicts
        ]
    )


@router.get("/", response_model=BookingResponseList, status_code=200)
async def list_bookings(db: Session = Depends(get_db), user_id_role: dict[str,str] = Depends(get_user_id_role)):
    
    check_admin_role(user_id_role)
    
    
    bookings = (
        db.query(Booking)
        .options(joinedload(Booking.room).joinedload(Booking.user))  # ensures room is loaded
        .all()
    )
    items = [
        BookingResponseWithUser(
            id=b.id,
            user_name=b.user.username,
            room_name=b.room.name,
            booking_date=b.booking_date,
            start_time=b.start_time,
            end_time=b.end_time,
            status=b.status,
            purpose=b.purpose,
            created_at=b.created_at,
        )
        for b in bookings
    ]
    return BookingResponseList(bookings=items)


# python
@router.put("/{booking_id}", response_model=BookingResponse, status_code=200)
async def update_booking(
        booking_id: int,
        request: BookingRequest,
        db: Session = Depends(get_db),
        user_id_role: dict[str,str] = Depends(get_user_id_role),
):

    user_id=user_id_role['user_id']

    if user_id_role['role'] in [UserRole.user.value, UserRole.manager.value ]:
        raise HTTPException(status_code=403, detail="Only users can create reviews")
    
    
    booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
    if booking.user_id != user_id:
        raise HTTPException(status_code=403, detail="Not authorized to update this booking")

    if request.start_time >= request.end_time:
        raise HTTPException(status_code=400, detail="start_time must be before end_time")

    # check for conflicts excluding current booking
    conflicts = db.query(Booking).filter(
        Booking.room_id == request.room_id,
        Booking.booking_date == request.booking_date,
        Booking.status != "cancelled",
        Booking.start_time < request.end_time,
        Booking.end_time > request.start_time,
        Booking.id != booking_id
    ).all()
    if conflicts:
        raise HTTPException(status_code=400, detail="Booking conflict with existing booking")

    booking.room_id = request.room_id
    booking.booking_date = request.booking_date
    booking.start_time = request.start_time
    booking.end_time = request.end_time
    booking.purpose = request.purpose
    booking.status = request.status

    db.commit()
   

    return BookingResponse(
        id=booking.id,
        room_name=booking.room.name,
        booking_date=booking.booking_date,
        start_time=booking.start_time,
        end_time=booking.end_time,
        status=booking.status,
        purpose=booking.purpose,
        created_at=booking.created_at
    )


@router.post("/{booking_id}/cancel", response_model=BookingResponse, status_code=200)
async def cancel_booking(
        booking_id: int,
        db: Session = Depends(get_db),
        user_id_role: dict[str,str] = Depends(get_user_id_role),
):
    booking = None
    user_id=user_id_role['user_id']
    user_role=user_id_role['role']

    if user_role in [UserRole.admin.value,UserRole.user.value,UserRole.manager.value] or user_id is not None:
        booking = db.query(Booking).filter(Booking.id == booking_id).first()
    if not booking:
        raise HTTPException(status_code=404, detail="Booking not found")
  

    booking.status = "cancelled"
    db.commit()
    

    return BookingResponse(
        id=booking.id,
        room_name=booking.room.name,
        booking_date=booking.booking_date,
        start_time=booking.start_time,
        end_time=booking.end_time,
        status=booking.status,
        purpose=booking.purpose,
        created_at=booking.created_at
    )
 











