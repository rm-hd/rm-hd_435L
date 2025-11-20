import logging
import threading
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException, FastAPI
from fastapi.params import Depends
from pydantic.v1 import EmailStr
from sqlalchemy.orm import Session, joinedload

from app.core.rabbitmq_client import RabbitMQClient
from app.database import get_db
from app.dependencies import get_user_id_role
from app.models import User, Booking
from app.schemas.booking_schema import BookingResponse, BookingResponseList
from app.schemas.user_schema import UserRegisterRequest, UserResponse, UserLoginRequest, UserUpdateRequest, \
    UserResponseList, UserLoginResponse
from app.security import hash_password, verify_password, create_access_token
from app.enums import UserRole




rabbitmq_client = RabbitMQClient("user-service")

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
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    if rabbitmq_client.connect():
        # Start consumer in background thread (if this service consumes)
        consumer_thread = threading.Thread(
            target=run_consumers,  # See below
            daemon=True
        )
        consumer_thread.start()

    yield

    # Shutdown
    rabbitmq_client.close()




router =APIRouter(
    prefix="/api/v1/users",
    tags=["users"]
)
def check_admin_role(user_id_role:dict[str,str]):
    user_id=user_id_role['user_id']
    user_role=user_id_role['role']

    if user_role != UserRole.admin.value or user_id is not None:
        raise HTTPException(status_code=403,detail="Not authorized to delete user")


@router.post("/register",status_code=201)
async def create_user(request:UserRegisterRequest,
                      db:Session=Depends(get_db)):
  
    user= User(request.username,request.email,hash_password(request.password),request.full_name)
    
    db.add(user)
    db.commit()
    rabbitmq_client.publish_event(
        event_name="user.created",
        payload={
            "user_id": user.id,
            "email": user.email,
            "full_name": user.full_name
        })
    return None

@router.post("/login",response_model=UserLoginResponse,status_code=200)
async def login_user(request:UserLoginRequest,db:Session=Depends(get_db)):
    
    user=db.query(User).filter(User.username==request.username).first()
    valid_password=verify_password(request.password,user.password_hash)
    
    if not valid_password:
        raise HTTPException(status_code=400,detail="Incorrect username or password")
    
    jwt=create_access_token(data={"sub":user.id,"role":user.role})
    user.last_login=datetime.now(timezone.utc)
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


