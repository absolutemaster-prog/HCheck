from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Personnel
from schemas import PersonnelCreate, PersonnelUpdate, PersonnelResponse
from security import require_admin

router = APIRouter(
    prefix="/api/v1/personnel",
    tags=["personnel"],
    dependencies=[Depends(require_admin)],
)


@router.get("/", response_model=List[PersonnelResponse])
def list_personnel(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return db.query(Personnel).offset(skip).limit(limit).all()


@router.get("/{personnel_id}", response_model=PersonnelResponse)
def get_personnel(personnel_id: UUID, db: Session = Depends(get_db)):
    p = db.query(Personnel).filter(Personnel.id == personnel_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Personnel not found")
    return p


@router.post("/", response_model=PersonnelResponse, status_code=201)
def create_personnel(data: PersonnelCreate, db: Session = Depends(get_db)):
    existing = db.query(Personnel).filter(Personnel.employee_id == data.employee_id).first()
    if existing:
        raise HTTPException(status_code=409, detail="Employee ID already exists")
    p = Personnel(**data.model_dump())
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


@router.put("/{personnel_id}", response_model=PersonnelResponse)
def update_personnel(personnel_id: UUID, data: PersonnelUpdate, db: Session = Depends(get_db)):
    p = db.query(Personnel).filter(Personnel.id == personnel_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Personnel not found")
    for key, value in data.model_dump(exclude_unset=True).items():
        setattr(p, key, value)
    db.commit()
    db.refresh(p)
    return p
