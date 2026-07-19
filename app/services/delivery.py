# Supplier-aware delivery estimation service for Smart Cart
import logging
from sqlalchemy import func
from ..database import SessionLocal
from .. import models

logger = logging.getLogger(__name__)

def estimate_delivery(pincode: str, product_id: int):
    """
    Computes delivery estimates based on supplier dispatch times and pincode check.
    """
    if not pincode or len(pincode.strip()) != 6 or not pincode.isdigit():
        return "Invalid pincode"

    db = SessionLocal()
    try:
        # Find active suppliers mapped to this product
        supplier_mappings = db.query(models.SupplierProduct).join(models.Supplier).filter(
            models.SupplierProduct.product_id == product_id,
            models.Supplier.active == True
        ).all()

        if not supplier_mappings:
            logger.warning(f"Fulfillment gap warning: Product ID {product_id} has no active suppliers assigned!")
            # Fall back to original flat estimate
            return "3-5 business days"

        # Prefer supplier with the lowest avg_dispatch_days
        best_mapping = min(supplier_mappings, key=lambda m: m.supplier.avg_dispatch_days)
        avg_days = best_mapping.supplier.avg_dispatch_days
        
        # Add shipping buffer (+2 to +4 days)
        min_est = avg_days + 2
        max_est = avg_days + 4
        return f"{min_est}-{max_est} business days"
    except Exception as e:
        logger.error(f"Error estimating delivery: {str(e)}")
        return "3-5 business days"
    finally:
        db.close()
