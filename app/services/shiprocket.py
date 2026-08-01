import uuid
import datetime

def check_pincode_serviceability(pincode: str):
    pincode = pincode.strip()
    if len(pincode) != 6 or not pincode.isdigit():
        return {"serviceable": False, "error": "Invalid pincode format. Must be 6 digits."}

    # Reject pincodes starting with 9 or 0 as mock unserviceable locations
    if pincode.startswith("9") or pincode.startswith("0"):
        return {"serviceable": False, "error": "We currently do not deliver to this pincode."}

    # Standard estimated delivery: 3 to 5 days
    est_days = 3
    if pincode.startswith("5"): # South India
        est_days = 2
    
    delivery_date = datetime.datetime.utcnow() + datetime.timedelta(days=est_days)
    return {
        "serviceable": True,
        "carrier": "Delhivery",
        "estimated_delivery_date": delivery_date,
        "estimated_days": est_days,
        "shipping_cost": 99.0 if est_days > 2 else 120.0
    }

def create_shiprocket_shipment(order_id: int, pincode: str):
    serviceability = check_pincode_serviceability(pincode)
    if not serviceability["serviceable"]:
        raise Exception(serviceability["error"])

    shiprocket_shipment_id = f"sr_ship_{uuid.uuid4().hex[:8]}"
    awb_number = f"AWB{uuid.uuid4().hex[:10].upper()}"
    carrier = serviceability["carrier"]
    
    return {
        "shiprocket_shipment_id": shiprocket_shipment_id,
        "awb_number": awb_number,
        "carrier_name": carrier,
        "estimated_delivery_date": serviceability["estimated_delivery_date"]
    }
