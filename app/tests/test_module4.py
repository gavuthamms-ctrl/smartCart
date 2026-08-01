import datetime
import json
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app import models
from app.services.shiprocket import check_pincode_serviceability
from app.services.razorpay import client as rzp_client
from app.services.invoice import generate_gst_invoice

def test_module4_features():
    print("--- RUNNING MODULE 4 INTERNAL BACKEND VERIFICATION TESTS ---")
    db = SessionLocal()
    try:
        # 1. Test Pincode Serviceability
        p1_res = check_pincode_serviceability("560001") # South India (Karnataka)
        print("[TEST 1] Pincode 560001 check deliverable:", p1_res["serviceable"], "estimated days:", p1_res["estimated_days"])
        assert p1_res["serviceable"] == True
        assert p1_res["estimated_days"] == 2

        p2_res = check_pincode_serviceability("999999") # Unserviceable (starts with 9)
        print("[TEST 1] Pincode 999999 check deliverable:", p2_res["serviceable"])
        assert p2_res["serviceable"] == False

        # 2. Test Razorpay Order Creation
        rzp_order = rzp_client.create_order(1999.0)
        print("[TEST 2] Razorpay Order ID created:", rzp_order["id"], "amount (paise):", rzp_order["amount"])
        assert rzp_order["id"].startswith("order_")
        assert rzp_order["amount"] == 199900

        # 3. Test GST Invoicing - Intra-state (Karnataka)
        # Seed temporary test order and address
        addr_ka = models.Address(
            user_id=1,
            name="KA Customer",
            phone="9876543210",
            pincode="560001",
            line1="KA street",
            city="Bengaluru",
            state="Karnataka"
        )
        db.add(addr_ka)
        db.commit()

        order_ka = models.Order(
            user_id=1,
            address_id=addr_ka.id,
            status="placed",
            payment_method="upi",
            payment_status="paid",
            subtotal=1000.0,
            discount_total=0.0,
            delivery_fee=0.0,
            total=1000.0
        )
        db.add(order_ka)
        db.commit()

        inv_ka = generate_gst_invoice(db, order_ka)
        breakdown_ka = json.loads(inv_ka.tax_breakdown)
        print("[TEST 3] Intra-state GST check (Karnataka): CGST:", breakdown_ka["cgst"], "SGST:", breakdown_ka["sgst"], "IGST:", breakdown_ka["igst"])
        assert breakdown_ka["cgst"] > 0
        assert breakdown_ka["sgst"] > 0
        assert breakdown_ka["igst"] == 0

        # 4. Test GST Invoicing - Inter-state (Other state, e.g. Delhi)
        addr_dl = models.Address(
            user_id=1,
            name="DL Customer",
            phone="9876543210",
            pincode="110001",
            line1="DL street",
            city="New Delhi",
            state="Delhi"
        )
        db.add(addr_dl)
        db.commit()

        order_dl = models.Order(
            user_id=1,
            address_id=addr_dl.id,
            status="placed",
            payment_method="upi",
            payment_status="paid",
            subtotal=1000.0,
            discount_total=0.0,
            delivery_fee=0.0,
            total=1000.0
        )
        db.add(order_dl)
        db.commit()

        inv_dl = generate_gst_invoice(db, order_dl)
        breakdown_dl = json.loads(inv_dl.tax_breakdown)
        print("[TEST 4] Inter-state GST check (Delhi): CGST:", breakdown_dl["cgst"], "SGST:", breakdown_dl["sgst"], "IGST:", breakdown_dl["igst"])
        assert breakdown_dl["cgst"] == 0
        assert breakdown_dl["sgst"] == 0
        assert breakdown_dl["igst"] > 0

        # Clean up seeded objects
        db.delete(inv_ka)
        db.delete(inv_dl)
        db.delete(order_ka)
        db.delete(order_dl)
        db.delete(addr_ka)
        db.delete(addr_dl)
        db.commit()
        print("[TESTS COMPLETED] All verification assertions passed successfully!")

    finally:
        db.rollback()
        db.close()

if __name__ == "__main__":
    test_module4_features()
