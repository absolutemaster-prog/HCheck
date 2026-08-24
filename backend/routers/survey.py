from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import get_db
from models import Personnel, VaccineCampaign, VaccineSurveyResponse
from schemas import SurveyResponse, SurveySubmit
from security import require_member


router = APIRouter(prefix="/api/v1/survey", tags=["survey"])


@router.get("/mine/{campaign_id}", response_model=SurveyResponse | None)
def get_my_survey(
    campaign_id: UUID,
    user: Personnel = Depends(require_member),
    db: Session = Depends(get_db),
):
    return (
        db.query(VaccineSurveyResponse)
        .filter(
            VaccineSurveyResponse.campaign_id == campaign_id,
            VaccineSurveyResponse.employee_id == user.id,
        )
        .first()
    )


@router.post("/submit", response_model=SurveyResponse, status_code=201)
def submit_survey(
    data: SurveySubmit,
    user: Personnel = Depends(require_member),
    db: Session = Depends(get_db),
):
    campaign = (
        db.query(VaccineCampaign)
        .filter(VaccineCampaign.id == data.campaign_id)
        .first()
    )
    today = date.today()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    if (
        campaign.status != "Active"
        or (campaign.start_date and campaign.start_date > today)
        or (campaign.end_date and campaign.end_date < today)
    ):
        raise HTTPException(status_code=409, detail="Campaign is not accepting responses")

    survey = VaccineSurveyResponse(
        campaign_id=data.campaign_id,
        employee_id=user.id,
        wants_vaccine=data.wants_vaccine,
        reason=data.reason,
    )
    db.add(survey)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Survey already submitted")
    db.refresh(survey)
    return survey
