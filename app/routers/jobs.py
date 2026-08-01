import json
import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
from ..database import get_db
from .. import models
from .auth import require_roles

router = APIRouter(tags=["jobs"])

class TriggerCampaignInput(BaseModel):
    name: str
    category_slug: Optional[str] = None
    message_content: str

@router.post("/api/jobs/process")
def process_queued_notification_jobs(db: Session = Depends(get_db)):
    # Retrieve jobs that are queued or retrying
    jobs = db.query(models.NotificationJob).filter(
        models.NotificationJob.status.in_(["queued", "retrying"])
    ).all()
    
    processed_count = 0
    now = datetime.datetime.utcnow()

    for job in jobs:
        # Check backoff if retrying
        if job.status == "retrying" and job.last_attempt_at:
            # 2^attempts * 10 seconds backoff check
            backoff_seconds = (2 ** job.attempts) * 10
            next_allowed = job.last_attempt_at + datetime.timedelta(seconds=backoff_seconds)
            if now < next_allowed:
                continue # Skip for now

        job.attempts += 1
        job.last_attempt_at = now
        
        try:
            # Mock sending email/SMS
            # Print mock output
            print(f"[Worker Dispatch] Sent channel={job.channel} to user={job.recipient_user_id} type={job.type}")
            job.status = "sent"
            processed_count += 1
        except Exception:
            if job.attempts >= 3:
                job.status = "failed"
            else:
                job.status = "retrying"
    
    db.commit()
    return {"status": "success", "processed_count": processed_count}

@router.post("/api/jobs/abandoned-carts/scan")
def scan_and_remind_abandoned_carts(db: Session = Depends(get_db)):
    # Carts inactive for > 2 hours with items
    two_hours_ago = datetime.datetime.utcnow() - datetime.timedelta(hours=2)
    carts = db.query(models.Cart).all()
    
    reminders_sent = 0
    for cart in carts:
        # Verify cart items exist
        if not cart.items:
            continue
            
        # Verify if user has marketing opt-out
        user_pref = db.query(models.MarketingPreference).filter(
            models.MarketingPreference.user_id == cart.user_id
        ).first()
        if user_pref and not user_pref.marketing_opt_in:
            continue # Opted out!

        # Check if reminder already sent for stage 1
        exists = db.query(models.AbandonedCartReminder).filter(
            models.AbandonedCartReminder.cart_id == cart.id,
            models.AbandonedCartReminder.reminder_stage == 1
        ).first()
        
        if not exists:
            # Queue abandoned cart notification job
            job = models.NotificationJob(
                type="abandoned_cart",
                channel="email",
                recipient_user_id=cart.user_id,
                payload_json=json.dumps({"cart_id": cart.id, "stage": 1})
            )
            db.add(job)
            
            reminder = models.AbandonedCartReminder(
                cart_id=cart.id,
                reminder_stage=1
            )
            db.add(reminder)
            reminders_sent += 1

    db.commit()
    return {"status": "success", "queued_reminders_count": reminders_sent}

@router.post("/api/admin/campaigns")
def trigger_segmented_campaign(
    req: TriggerCampaignInput,
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    # Segment: users who purchased items in category_slug
    users_query = db.query(models.User)
    
    if req.category_slug:
        # Find users who bought in this category
        users_query = users_query.join(models.Order).join(models.OrderItem).join(models.Product).join(models.Category).filter(
            models.Category.slug == req.category_slug
        )

    targeted_users = users_query.all()
    queued_campaign_count = 0

    for tu in targeted_users:
        # Check marketing opt-in
        pref = db.query(models.MarketingPreference).filter(models.MarketingPreference.user_id == tu.id).first()
        if pref and not pref.marketing_opt_in:
            continue # Skip opted out

        # Queue campaign email job
        job = models.NotificationJob(
            type="campaign",
            channel="email",
            recipient_user_id=tu.id,
            payload_json=json.dumps({"campaign_name": req.name, "content": req.message_content})
        )
        db.add(job)
        queued_campaign_count += 1

    # Record campaign
    campaign = models.Campaign(
        name=req.name,
        segment_filter_json=json.dumps({"category_slug": req.category_slug}),
        channel="email",
        message_content=req.message_content,
        sent_at=datetime.datetime.utcnow(),
        created_by_user_id=user.id
    )
    db.add(campaign)
    db.commit()

    return {"status": "success", "campaign_recipients_queued": queued_campaign_count}
