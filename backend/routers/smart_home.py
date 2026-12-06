"""Smart home devices.

No device integration exists yet, so there are no devices to list or control.
This used to return three made-up devices with invented readings (an air
purifier at "85% PM2.5 reduction", a humidity sensor at 45%, an HVAC unit).
Now it returns an empty list and says why, until a real integration such as
AirGradient's local API is added.
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from utils.auth_utils import get_current_user
from models.schemas import User


class SmartHomeDevice(BaseModel):
    id: str
    name: str
    type: str
    status: str
    location: str
    last_updated: datetime
    data: Optional[Dict[str, Any]] = None


router = APIRouter()

NOT_CONNECTED = "No smart home devices are connected yet. Device support is not built."


@router.get("/devices", response_model=List[SmartHomeDevice])
async def get_devices(current_user: User = Depends(get_current_user)):
    return []


@router.post("/devices")
async def add_device(device: Dict[str, Any], current_user: User = Depends(get_current_user)):
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=NOT_CONNECTED)


@router.post("/devices/{device_id}/control")
async def control_device(device_id: str, command: Dict[str, Any], current_user: User = Depends(get_current_user)):
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_CONNECTED)


@router.delete("/devices/{device_id}")
async def remove_device(device_id: str, current_user: User = Depends(get_current_user)):
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NOT_CONNECTED)


@router.post("/automation/trigger")
async def trigger_automation(payload: Dict[str, Any], current_user: User = Depends(get_current_user)):
    raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail=NOT_CONNECTED)


@router.get("/automation/rules")
async def get_automation_rules(current_user: User = Depends(get_current_user)):
    return {"rules": [], "note": NOT_CONNECTED}
