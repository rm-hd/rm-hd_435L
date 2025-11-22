from typing import Optional

from aiocache.serializers import JsonSerializer
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.dependencies import get_user_id_role
from app.enums import UserRole
from app.models import Room, Equipment, RoomEquipment
from app.schemas.room_schema import RoomCreateRequest, RoomUpdateRequest, RoomResponseList, RoomResponse
from aiocache import Cache

router=APIRouter(
    prefix="/api/v1/rooms",
    tags=["rooms"]
)
cache=Cache(Cache.MEMORY,serializer=JsonSerializer())
def check_admin_manager_role(user_id_role:dict[str,str]):
    user_id=user_id_role['user_id']
    user_role=user_id_role['role']

    if user_role not in [UserRole.admin.value,UserRole.manager.value] or user_id is not None:
        raise HTTPException(status_code=403,detail="Not authorized to perform this action")

@router.post("/create",status_code=201)
async def create_room(request:RoomCreateRequest, db:Session=Depends(get_db), user_id_role:dict[str,str]=Depends(get_user_id_role)):

    check_admin_manager_role(user_id_role)
    
    room= Room(request.name,request.capacity,request.location,request.status)
    
    db.add(room)
    db.commit()
    return None
    
@router.put("/update{room_id}",status_code=204)
async def update_room(room_id:str, request:RoomUpdateRequest,
                      db:Session=Depends(get_db), user_id_role:dict[str,str]=Depends(get_user_id_role)):
    check_admin_manager_role(user_id_role)
    
    room:Room|None=(db.query(Room)
                         .options(joinedload(Room.room_equipment))
                         .filter(Room.id==room_id).first())
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    equip=db.query(Equipment).filter(Equipment.name==request.equipment.name).all()
    
    room.room_equipment.clear()
    
    equipments=[{"id":eq.id,"quantity":eq2.quantity}
                for eq in equip 
                for eq2 in request.equipment if eq.name==request.equipment.name]
  
    
    for eq in equipments:
        room.room_equipment.append(RoomEquipment(room_id=room_id,equipment_id=eq.id,quantity=1))
        
        
    room.name=request.name
    room.capacity=request.capacity
    room.location=request.location
    room.status=request.status
    db.commit()
    return None


@router.delete("/delete{name}",status_code=204)
async def delete_room(name:str, db:Session=Depends(get_db), user_id_role:dict[str,str]=Depends(get_user_id_role)):

    check_admin_manager_role(user_id_role)
    
    room:Room|None=(db.query(Room)
                         .filter(Room.name==name).first())
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    
    db.delete(room)
    db.commit()
    return None


@router.get("/",response_model=RoomResponseList,status_code=200)
async def get_available_rooms(
        capacity: Optional[int] = None,
        location: Optional[str] = None,
        equipment: Optional[str] = None,
        db: Session = Depends(get_db),
        user_id_role: dict[str,str] = Depends(get_user_id_role)
):
    user_id=user_id_role['user_id']
    cached_rooms = await cache.get(f"rooms:{user_id}")
    if cached_rooms:
        rooms=cached_rooms
    else:
     query = db.query(Room).options(joinedload(Room.room_equipment).joinedload(RoomEquipment.equipment))
    
     if capacity is not None:
        query = query.filter(Room.capacity >= capacity)

     if location is not None:
        query = query.filter(Room.location == location)

     if equipment is not None:
        query = query.join(Room.room_equipment).filter(Equipment.name == equipment)

     rooms = query.all()
    
    response= [
    RoomResponse(name= room.name,
                 capacity=  room.capacity,
                 location= room.location,
                 is_available= room.is_available,
                 equipments=[eq.name for eq in room.room_equipment.equipment])
    for room in rooms]
    return RoomResponseList(rooms=response)
   

@router.get("/status/{name}",status_code=200)
async def get_room_status(name:str, db:Session=Depends(get_db), user_id_role:dict[str,str]=Depends(get_user_id_role)):
    
    
    user_id=user_id_role['user_id']

    cached_status = await cache.get(f"status:{user_id}")
    if cached_status:
     status=cached_status
    else:
     room:Room|None=(db.query(Room)
                         .filter(Room.name==name).first())
     if not room:
            raise HTTPException(status_code=404, detail="Room not found")
     status=room.is_available
    await cache.set(f"status:{user_id}", status, ttl=300)
    return {"status":status}