# Order Routing & Fulfillment Service for Smart Cart
import logging
from sqlalchemy.orm import Session
from .. import models

logger = logging.getLogger(__name__)

# Valid progressive order status transitions map
STATUS_TRANSITION_MAP = {
    "placed": ["confirmed", "cancelled"],
    "confirmed": ["packed", "cancelled"],
    "packed": ["shipped", "cancelled"],
    "shipped": ["out_for_delivery"],
    "out_for_delivery": ["delivered"],
    "delivered": ["returned"],
    "returned": ["refunded"],
    "cancelled": [],
    "refunded": []
}

def route_order_to_supplier(db: Session, order_id: int):
    """
    Determines correct supplier for each OrderItem and updates supplier_id.
    """
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        return False

    routed_all = True
    for item in order.items:
        # Find active suppliers for this product
        supplier_mappings = db.query(models.SupplierProduct).join(models.Supplier).filter(
            models.SupplierProduct.product_id == item.product_id,
            models.Supplier.active == True
        ).all()

        if not supplier_mappings:
            logger.warning(f"Fulfillment manual flag: OrderItem ID {item.id} has no eligible suppliers mapped.")
            routed_all = False
            continue

        # Select supplier with lowest avg_dispatch_days
        best_mapping = min(supplier_mappings, key=lambda m: m.supplier.avg_dispatch_days)
        item.supplier_id = best_mapping.supplier_id

    db.commit()
    return routed_all

def update_order_status(db: Session, order_id: int, new_status: str, tracking_id: str = None, note: str = None):
    """
    Enforces logical state transitions and updates OrderStatusHistory.
    """
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise Exception("Order not found")

    current = order.status
    allowed_next = STATUS_TRANSITION_MAP.get(current, [])

    # Validate logical transition jump
    if new_status not in allowed_next:
         raise Exception(f"Illegal transition: Cannot change order status from '{current}' to '{new_status}'.")

    # If shipped, require tracking ID
    if new_status == "shipped" and not tracking_id:
        raise Exception("Tracking ID is required to ship the order.")

    # Update states
    order.status = new_status
    for item in order.items:
        item.item_status = new_status
        if new_status == "shipped" and tracking_id:
            item.tracking_id = tracking_id

    # Append to OrderStatusHistory timeline logs
    history = models.OrderStatusHistory(
        order_id=order.id,
        status=new_status,
        note=note or f"Order status updated to {new_status}."
    )
    db.add(history)
    db.commit()

    # Trigger customer notification stub
    send_customer_notification_stub(order.user_id, order.id, new_status)
    return order

def send_customer_notification_stub(user_id: int, order_id: int, status: str):
    print(f"[NOTIFICATION HOOK]: Notifying Customer ID {user_id} regarding Order #{order_id} state transition to: '{status}'")
