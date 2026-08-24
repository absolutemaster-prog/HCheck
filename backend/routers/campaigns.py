from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from audit import add_audit_event, add_view_events
from database import get_db
from models import VaccineCampaign, VaccineSurveyResponse, Personnel
from schemas import CampaignCreate, CampaignUpdate, CampaignResponse, SurveyWithEmployee
from security import require_admin, require_member

router = APIRouter(prefix="/api/v1/campaigns", tags=["campaigns"])


@router.get("/", response_model=List[CampaignResponse])
def list_campaigns(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    _user: Personnel = Depends(require_member),
):
    return db.query(VaccineCampaign).offset(skip).limit(limit).all()


@router.get("/{campaign_id}", response_model=CampaignResponse)
def get_campaign(
    campaign_id: UUID,
    db: Session = Depends(get_db),
    _user: Personnel = Depends(require_member),
):
    c = db.query(VaccineCampaign).filter(VaccineCampaign.id == campaign_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return c


@router.post("/", response_model=CampaignResponse, status_code=201)
def create_campaign(
    data: CampaignCreate,
    db: Session = Depends(get_db),
    admin: Personnel = Depends(require_admin),
):
    values = data.model_dump(exclude={"created_by"})
    c = VaccineCampaign(**values, created_by=admin.id)
    db.add(c)
    db.flush()
    add_audit_event(db, action="admin.campaign_create", outcome="success", actor=admin, object_type="campaign", object_id=c.id)
    db.commit()
    db.refresh(c)
    return c


@router.put("/{campaign_id}", response_model=CampaignResponse)
def update_campaign(
    campaign_id: UUID,
    data: CampaignUpdate,
    db: Session = Depends(get_db),
    _admin: Personnel = Depends(require_admin),
):
    c = db.query(VaccineCampaign).filter(VaccineCampaign.id == campaign_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Campaign not found")
    changes = data.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(c, key, value)
    add_audit_event(db, action="admin.campaign_update", outcome="success", actor=_admin, object_type="campaign", object_id=c.id, metadata={"fields": sorted(changes.keys())})
    db.commit()
    db.refresh(c)
    return c


@router.get("/{campaign_id}/surveys", response_model=List[SurveyWithEmployee])
def list_survey_responses(
    campaign_id: UUID,
    db: Session = Depends(get_db),
    _admin: Personnel = Depends(require_admin),
):
    campaign = db.query(VaccineCampaign).filter(VaccineCampaign.id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    rows = (
        db.query(VaccineSurveyResponse, Personnel)
        .join(Personnel, VaccineSurveyResponse.employee_id == Personnel.id)
        .filter(VaccineSurveyResponse.campaign_id == campaign_id)
        .all()
    )
    add_view_events(db, action="health.survey_view", actor=_admin, targets=[person for _, person in rows], object_type="survey_response")
    db.commit()

    return [
        SurveyWithEmployee(
            id=sr.id,
            campaign_id=sr.campaign_id,
            employee_id=sr.employee_id,
            wants_vaccine=sr.wants_vaccine,
            reason=sr.reason,
            submitted_at=sr.submitted_at,
            employee_id_str=p.employee_id,
            employee_name=p.full_name,
        )
        for sr, p in rows
    ]
