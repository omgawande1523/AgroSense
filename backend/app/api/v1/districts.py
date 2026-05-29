from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List, Dict
from pydantic import BaseModel
from app.core.database import get_db
from app.models.schema import District
from app.ml.gnn import ADJACENCY_LIST

router = APIRouter()

class DistrictOut(BaseModel):
    id: int
    name: str
    latitude: float
    longitude: float

    class Config:
        from_attributes = True

class AdjacencyGraphOut(BaseModel):
    districts: List[DistrictOut]
    adjacency: Dict[str, List[str]]

@router.get("/", response_model=List[DistrictOut])
def get_districts(db: Session = Depends(get_db)):
    return db.query(District).all()

@router.get("/adjacency", response_model=AdjacencyGraphOut)
def get_adjacency_graph(db: Session = Depends(get_db)):
    districts = db.query(District).all()
    
    return AdjacencyGraphOut(
        districts=[DistrictOut.from_orm(d) for d in districts],
        adjacency=ADJACENCY_LIST
    )
