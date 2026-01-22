from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Organization, User, UserRole, BranchType
from auth_utils import get_current_active_user

router = APIRouter(prefix="/organizations", tags=["Organizations"])

@router.post("/", response_model=Organization)
async def create_organization(
    org: Organization, 
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # if current_user.role != UserRole.ADMIN:
    #     raise HTTPException(status_code=403, detail="Not authorized")

    existing = session.query(Organization).filter(Organization.name == org.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Organization already exists")

    session.add(org)
    session.commit()
    session.refresh(org)
    return org

@router.get("/", response_model=List[Organization])
async def read_organizations(
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return session.query(Organization).all()

@router.delete("/{org_id}")
async def delete_organization(
    org_id: int,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=403, detail="Not authorized")
        
    org = session.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
        
    session.delete(org)
    session.commit()
    return {"ok": True}
