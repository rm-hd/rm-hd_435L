import logging
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.params import Depends
from pydantic.v1 import EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session, joinedload

from Userapp.dependencies import get_user_id_role
from Userapp.models import User, Booking
from Userapp.schemas.booking_schema import BookingResponse, BookingResponseList

from Userapp.schemas.user_schema import UserRegisterRequest, UserResponse, UserLoginRequest, UserUpdateRequest, \
    UserResponseList, UserLoginResponse
from Userapp.security import hash_password, verify_password, create_access_token
from Userapp.enums import UserRole

from Userapp.rabbitmq_instance import rabbitmq_client

from Userapp.database import get_db
logger = logging.getLogger(__name__)

def run_consumers():
    """If user-service needs to consume events"""
    # Example: Listen for "payment.succeeded" from payment-service
    rabbitmq_client.start_consuming(
        queue_name="user_service_queue",
        event_handlers={
            "payment.succeeded": handle_payment_success
        }
    )

def handle_payment_success(payload: dict):
    # Activate user account
    user_id = payload['user_id']
    # Update DB...
    logging.info(f"User {user_id} activated after payment")


router =APIRouter(
    prefix="/api/v1/users",
    tags=["users"]
)
def check_admin_role(user_id_role:dict[str,str]):
    user_id=user_id_role['user_id']
    user_role=user_id_role['role']

    if user_role != UserRole.admin.value or user_id is not None:
        raise HTTPException(status_code=403,detail="Not authorized to delete user")


@router.post("/register", status_code=201)
async def create_user(request: UserRegisterRequest,
                      db: Session = Depends(get_db)):
    """Create a new user"""
    logger.info(f"Register request received: {request.username}")

    if not request:
        raise HTTPException(status_code=400, detail="Invalid username or password")

    try:
        # Log before creating user
        logger.info(f"Creating user with username: {request.username}")

        user = User(
            username=request.username,
            email=request.email,
            password_hash=hash_password(request.password),
            full_name=request.full_name
        )

        logger.info(f"User object created successfully")

    except Exception as e:
        logger.error(f"Error creating User object: {str(e)}", exc_info=True)
        raise HTTPException(status_code=400, detail=f"Model error: {str(e)}")

    if not user:
        raise HTTPException(status_code=400, detail="Invalid username or password")

    try:
        logger.info(f"Adding user to database")
        db.add(user)
        db.commit()
        logger.info(f"User committed successfully")

    except Exception as e:
        logger.error(f"Database error: {str(e)}", exc_info=True)
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Database error: {str(e)}")

    try:
        db.refresh(user)
    except Exception as e:
        logger.error(f"Error refreshing user: {str(e)}", exc_info=True)

    logger.info(f"User {user.id} registered successfully")
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "message": "User registered successfully"
    }

@router.post("/login",response_model=UserLoginResponse,status_code=200)
async def login_user(request:UserLoginRequest,db:Session=Depends(get_db)):
    
    user=db.query(User).filter(User.username==request.username).first()
    logger.info(f"User {user.username} logged in successfully")
    if not user:
        raise HTTPException(status_code=400, detail="Incorrect username or password")
    
    valid_password=verify_password(request.password,user.password_hash)
    logger.info(f"Password verified for user {user.username}")
    if not valid_password:
        raise HTTPException(status_code=400,detail="Incorrect username or password")

    jwt=create_access_token(data={"sub":user.id,"role":user.role})
    user.last_login=datetime.now(timezone.utc)
    db.commit()
    
    res=UserLoginResponse(
        token=jwt,
        username=user.username,
        email=EmailStr(user.email),
        role=user.role
    )
    return res
@router.put("/update",status_code=204)
async def update_user(request:UserUpdateRequest,
                      target_name:Optional[str]=None,
                      db:Session=Depends(get_db), user_id_role:dict[str,str]=Depends(get_user_id_role)):
    
    user_id=user_id_role['user_id']
    user_role=user_id_role['role']
    
    if user_role not in [UserRole.admin,UserRole.user,UserRole.manager]:
        raise HTTPException(status_code=403,detail="Not authorized to update user")
    if target_name is None:
     user=db.query(User).filter(User.id==user_id).first()
    else:
        user=db.query(User).filter(User.username==target_name).first()
    if not user:
        raise HTTPException(status_code=404,detail="User not found")
    
    user.username=request.username
    user.email=request.email 
    user.full_name=request.full_name
    user.password_hash=hash_password(request.password)
    user.is_active=request.is_active
    
    db.commit()
    return None

@router.delete("/users/delete/{name}",response_model=UserResponse,status_code=200)
async def delete_user(name:str,
                      db:Session=Depends(get_db), user_id_role:dict[str,str]=Depends(get_user_id_role)):


    check_admin_role(user_id_role)
    
    user=db.query(User).filter(User.username==name).first()
    
    if not user:
        raise HTTPException(status_code=404,detail="User not found")
    
    db.delete(user)
    db.commit()
   
    return None


@router.get("/",response_model=UserResponseList,status_code=200)
async def get_all_users(db:Session=Depends(get_db), user_id_role:dict[str,str]=Depends(get_user_id_role)):

    check_admin_role(user_id_role)
    
    users=db.query(User).all()
    user_list=[]
    for user in users:
        user_list.append(
            UserResponse(
                username=str(user.username),
                email=EmailStr(user.email),
                role=str(user.role)
            )
        )
    return UserResponseList(users=user_list)
@router.get("/{name}",response_model=UserResponse,status_code=200)
async def get_all_users(name:str, db:Session=Depends(get_db), user_id_role:dict[str,str]=Depends(get_user_id_role)):


    check_admin_role(user_id_role)
    
    user=db.query(User).filter(User.username==name).first()

    return UserResponse(
                username=user.username,
                email=EmailStr(user.email),
                role=user.role
 )

@router.get("/bookings",response_model=BookingResponseList,status_code=200)
async def get_user_bookings(name:Optional[str], db:Session=Depends(get_db), user_id_role:dict[str,str]=Depends(get_user_id_role)):

    if user_id_role['role'] !=UserRole.manager.value :
        raise HTTPException(status_code=403, detail="Only users can create reviews")
    
 
   
    if name is None:
       user=(db.query(User).filter(User.id==user_id_role['user_id'])
          .options(joinedload(User.bookings).joinedload(Booking.room))).first()
    else:
        user=(db.query(User).filter(User.username==name)
              .options(joinedload(User.bookings).joinedload(Booking.room))).first()
    
    booking_res=[]

    for booking in user.bookings:
        booking_res.append(BookingResponse(
           id= booking.id,
            room_name= booking.room.name,
            booking_date=  booking.booking_date,
            start_time= booking.start_time,
            end_time= booking.end_time,
            status=  booking.status,
            purpose=booking.purpose,
            created_at=booking.created_at
        ))
        
    
    return BookingResponseList(
                bookings=user.bookings
 )


@router.put("/changePassword/{name}",status_code=204)
async def change_user_password(name:str,
                      new_password:str,
                      db:Session=Depends(get_db), user_id_role:dict[str,str]=Depends(get_user_id_role)):
    
    check_admin_role(user_id_role)
    
    user=db.query(User).filter(User.username==name).first()
    
    if not user:
        raise HTTPException(status_code=404,detail="User not found")
    
    user.password_hash=hash_password(new_password)
    
    db.commit()
    return None

@router.put("/assignRole/{name}",status_code=204)
async def change_user_password(name:str,
                               new_role:str,
                               db:Session=Depends(get_db), 
                               user_id_role:dict[str,str]=Depends(get_user_id_role)):

    check_admin_role(user_id_role)

    user=db.query(User).filter(User.username==name).first()

    if not user:
        raise HTTPException(status_code=404,detail="User not found")

    user.role=new_role

    db.commit()
    return None


