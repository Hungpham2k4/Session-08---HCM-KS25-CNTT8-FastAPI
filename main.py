from fastapi import FastAPI, HTTPException, Query, Path
from pydantic import BaseModel, Field
from enum import Enum

app = FastAPI(title="Logistics Management API")

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

class CarrierStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    SUSPENDED = "SUSPENDED"

class ShiftEnum(str, Enum):
    MORNING = "MORNING"
    AFTERNOON = "AFTERNOON"
    NIGHT = "NIGHT"

class CarrierBase(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: CarrierStatus

class CarrierCreate(CarrierBase):
    pass

class ShipmentCreate(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: str
    shift: ShiftEnum

# --- API CARRIERS ---
@app.post("/carriers", status_code=201)
def create_carrier(carrier: CarrierCreate):
    for c in carriers:
        if c["code"] == carrier.code:
            raise HTTPException(status_code=400, detail="Carrier code must be unique")
    
    new_id = max([c["id"] for c in carriers], default=0) + 1
    new_carrier = {"id": new_id, **carrier.dict()}
    carriers.append(new_carrier)
    return new_carrier

@app.get("/carriers")
def get_carriers(
    keyword: str | None = Query(None, description="Search by code or name"),
    status: CarrierStatus | None = Query(None),
    min_weight: int | None = Query(None)
):
    result = carriers
    if keyword:
        kw = keyword.lower()
        result = [c for c in result if kw in c["code"].lower() or kw in c["name"].lower()]
    if status:
        result = [c for c in result if c["status"] == status]
    if min_weight is not None:
        result = [c for c in result if c["max_weight_capacity"] >= min_weight]
    return result

@app.get("/carriers/{carrier_id}")
def get_carrier(carrier_id: int):
    for c in carriers:
        if c["id"] == carrier_id:
            return c
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.put("/carriers/{carrier_id}")
def update_carrier(carrier_id: int, carrier_update: CarrierCreate):
    for i, c in enumerate(carriers):
        if c["id"] == carrier_id:
            # Check unique code
            if c["code"] != carrier_update.code and any(x["code"] == carrier_update.code for x in carriers):
                raise HTTPException(status_code=400, detail="Carrier code must be unique")
            carriers[i].update(carrier_update.dict())
            return carriers[i]
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.delete("/carriers/{carrier_id}", status_code=204)
def delete_carrier(carrier_id: int):
    for i, c in enumerate(carriers):
        if c["id"] == carrier_id:
            carriers.pop(i)
            return
    raise HTTPException(status_code=404, detail="Carrier not found")

@app.post("/shipments", status_code=201)
def create_shipment(shipment: ShipmentCreate):
    carrier = next((c for c in carriers if c["id"] == shipment.carrier_id), None)
    if not carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")
    
    if carrier["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail="Carrier is not ACTIVE")
    
    if shipment.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(status_code=400, detail="Total weight exceeds carrier's maximum capacity")
    
    conflict = any(
        s["carrier_id"] == shipment.carrier_id and 
        s["dispatch_date"] == shipment.dispatch_date and 
        s["shift"] == shipment.shift
        for s in shipments
    )
    if conflict:
        raise HTTPException(status_code=400, detail="Carrier is already scheduled for this shift on this date")

    new_id = max([s["id"] for s in shipments], default=0) + 1
    new_shipment = {"id": new_id, **shipment.dict()}
    shipments.append(new_shipment)
    return new_shipment

@app.get("/shipments")
def get_shipments():
    return shipments