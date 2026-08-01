import json
import datetime
from sqlalchemy.orm import Session
from .. import models

GSTIN_SMART_CART = "29AAAAA1111A1Z1"
REGISTERED_STATE = "karnataka"

def generate_gst_invoice(db: Session, order: models.Order):
    # Check if invoice already exists
    existing = db.query(models.Invoice).filter(models.Invoice.order_id == order.id).first()
    if existing:
        return existing

    # Find address state
    state = "Karnataka"
    if order.address and order.address.state:
        state = order.address.state.strip().lower()

    # Calculate tax breakdown
    # 18% GST built-in or added? We will calculate 18% tax from order.subtotal
    # Tax amount = subtotal * 18 / 118 (if inclusive) or subtotal * 18% (if exclusive).
    # Since prices are inclusive, we extract tax from subtotal:
    tax_rate = 0.18
    taxable_value = order.subtotal / (1.0 + tax_rate)
    tax_total = order.subtotal - taxable_value

    cgst = 0.0
    sgst = 0.0
    igst = 0.0

    if state == REGISTERED_STATE:
        # Intra-state
        cgst = tax_total / 2.0
        sgst = tax_total / 2.0
    else:
        # Inter-state
        igst = tax_total

    tax_breakdown = {
        "taxable_value": round(taxable_value, 2),
        "cgst": round(cgst, 2),
        "sgst": round(sgst, 2),
        "igst": round(igst, 2),
        "tax_total": round(tax_total, 2)
    }

    # Generate sequential invoice number: INV-2026-0001
    current_year = datetime.datetime.utcnow().year
    count = db.query(models.Invoice).count()
    invoice_number = f"INV-{current_year}-{str(count + 1).zfill(4)}"

    # Save to DB
    invoice = models.Invoice(
        order_id=order.id,
        invoice_number=invoice_number,
        gstin=GSTIN_SMART_CART,
        tax_breakdown=json.dumps(tax_breakdown)
    )
    db.add(invoice)
    
    # Update order tax amount
    order.tax_amount = round(tax_total, 2)
    db.commit()
    db.refresh(invoice)
    
    return invoice
