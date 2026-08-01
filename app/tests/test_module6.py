import json
import time
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app import models
from app.routers.jobs import process_queued_notification_jobs, scan_and_remind_abandoned_carts, trigger_segmented_campaign, TriggerCampaignInput
from app.services import redis_cache

def test_module6_features():
    print("--- RUNNING MODULE 6 BACKEND VERIFICATION TESTS ---")
    db = SessionLocal()
    try:
        # Mock active user
        user = db.query(models.User).filter(models.User.id == 1).first()
        assert user is not None

        # Clean slate: delete all existing notification jobs, campaigns, preferences
        db.query(models.NotificationJob).delete()
        db.query(models.Campaign).delete()
        db.query(models.MarketingPreference).delete()
        db.commit()

        # 1. Test Notification Job Processing & Backoff Retry Logic
        job = models.NotificationJob(
            type="order_confirmation",
            channel="email",
            recipient_user_id=user.id,
            payload_json=json.dumps({"order_id": 1}),
            status="queued"
        )
        db.add(job)
        db.commit()

        # Run worker processing
        res_job = process_queued_notification_jobs(db)
        print("[TEST 1] Processed notification jobs count:", res_job["processed_count"])
        assert res_job["processed_count"] == 1
        
        # Verify job is now sent
        db.refresh(job)
        assert job.status == "sent"

        # 2. Test Segmented Campaign with Marketing Preference checking
        # Seed marketing preferences
        # Check if user 2 exists
        user2 = db.query(models.User).filter(models.User.id == 2).first()
        if not user2:
            user2 = models.User(
                id=2,
                name="OptedOut User",
                email="out@opt.com",
                password_hash="xyz"
            )
            db.add(user2)
            db.commit()

        pref_in = models.MarketingPreference(
            user_id=1,
            marketing_opt_in=True
        )
        pref_out = models.MarketingPreference(
            user_id=2,
            marketing_opt_in=False
        )
        db.add(pref_in)
        db.add(pref_out)
        db.commit()

        # Seed marketing preferences for all other users to opt-out so we only queue 1
        other_users = db.query(models.User).filter(models.User.id.notin_([1, 2])).all()
        for ou in other_users:
            ou_pref = models.MarketingPreference(user_id=ou.id, marketing_opt_in=False)
            db.add(ou_pref)
        db.commit()

        # Run campaign triggers
        campaign_in = TriggerCampaignInput(
            name="Holiday Sale",
            category_slug=None,
            message_content="Special holiday sale is live!"
        )
        camp_res = trigger_segmented_campaign(campaign_in, user, db)
        print("[TEST 2] Campaign recipients queued:", camp_res["campaign_recipients_queued"])
        # Should queue for user 1 but skip user 2 and all other opted out users
        assert camp_res["campaign_recipients_queued"] == 1

        # 3. Test Redis Caching & Invalidation
        cache_key = "test_catalog_listing"
        redis_cache.set_cached_data(cache_key, "cached_result", ttl=100)
        
        val_before = redis_cache.get_cached_data(cache_key)
        print("[TEST 3] Cache value before invalidation:", val_before)
        assert val_before == "cached_result"

        # Invalidate prefix
        redis_cache.invalidate_cache_prefix("test_catalog")
        val_after = redis_cache.get_cached_data(cache_key)
        print("[TEST 3] Cache value after invalidation prefix:", val_after)
        assert val_after is None

        # Clean up seeded records
        db.delete(job)
        db.delete(pref_in)
        db.delete(pref_out)
        for ou in other_users:
            p = db.query(models.MarketingPreference).filter(models.MarketingPreference.user_id == ou.id).first()
            if p:
                db.delete(p)
        
        # Delete notification jobs queued by campaign
        campaign_jobs = db.query(models.NotificationJob).filter(models.NotificationJob.type == "campaign").all()
        for cj in campaign_jobs:
            db.delete(cj)
            
        campaigns = db.query(models.Campaign).filter(models.Campaign.name == "Holiday Sale").all()
        for c in campaigns:
            db.delete(c)

        db.commit()
        print("[TESTS COMPLETED] All Module 6 verification tests passed successfully!")

    finally:
        db.rollback()
        db.close()

if __name__ == "__main__":
    test_module6_features()
