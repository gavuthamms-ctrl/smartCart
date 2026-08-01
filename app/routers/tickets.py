from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from ..database import get_db
from .. import models
from .auth import get_current_user, require_roles

router = APIRouter(tags=["tickets"])

class CreateTicketInput(BaseModel):
    category: str # order_issue, product_question, return_refund, payment_issue, other
    order_id: Optional[int] = None
    message_text: str

class PostMessageInput(BaseModel):
    message_text: str

@router.post("/api/tickets")
def create_support_ticket(
    req: CreateTicketInput,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to open a support ticket.")

    ticket = models.SupportTicket(
        user_id=user.id,
        order_id=req.order_id,
        category=req.category,
        status="open"
    )
    db.add(ticket)
    db.commit()
    db.refresh(ticket)

    # Add initial message
    msg = models.SupportTicketMessage(
        ticket_id=ticket.id,
        sender_user_id=user.id,
        sender_role=user.role if user.role == "admin" else "customer",
        message_text=req.message_text
    )
    db.add(msg)
    db.commit()
    return ticket

@router.get("/api/tickets")
def list_my_tickets(
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in")
    tickets = db.query(models.SupportTicket).filter(models.SupportTicket.user_id == user.id).all()
    return [{
        "id": t.id,
        "category": t.category,
        "status": t.status,
        "order_id": t.order_id,
        "created_at": t.created_at.strftime("%Y-%m-%d %H:%M:%S")
    } for t in tickets]

@router.get("/api/tickets/{ticket_id}")
def get_ticket_details(
    ticket_id: int,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in")

    ticket = db.query(models.SupportTicket).filter(models.SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found.")

    # Guard: must be owner or admin
    if ticket.user_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied.")

    msgs = [{
        "id": m.id,
        "sender_name": m.sender.name if m.sender else "Deleted User",
        "sender_role": m.sender_role,
        "message_text": m.message_text,
        "created_at": m.created_at.strftime("%Y-%m-%d %H:%M:%S")
    } for m in ticket.messages]

    return {
        "id": ticket.id,
        "category": ticket.category,
        "status": ticket.status,
        "order_id": ticket.order_id,
        "created_at": ticket.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "messages": msgs
    }

@router.post("/api/tickets/{ticket_id}/messages")
def reply_to_ticket(
    ticket_id: int,
    req: PostMessageInput,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in")

    ticket = db.query(models.SupportTicket).filter(models.SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found.")

    if ticket.user_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied.")

    # Determine role and status transition
    role = "admin" if user.role == "admin" else "customer"
    new_status = "awaiting_customer" if role == "admin" else "awaiting_admin"

    ticket.status = new_status

    msg = models.SupportTicketMessage(
        ticket_id=ticket.id,
        sender_user_id=user.id,
        sender_role=role,
        message_text=req.message_text
    )
    db.add(msg)
    db.commit()

    # Trigger transactional email alert log
    print(f"[Email Alert] Reply from {role} logged for Ticket #{ticket.id}. Email notification triggered.")

    return {"status": "success", "ticket_status": ticket.status}

@router.post("/api/tickets/{ticket_id}/resolve")
def resolve_ticket(
    ticket_id: int,
    user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    ticket = db.query(models.SupportTicket).filter(models.SupportTicket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found.")

    if ticket.user_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Access denied.")

    ticket.status = "resolved"
    db.commit()
    return {"status": "success", "ticket_status": ticket.status}

@router.get("/api/admin/tickets")
def list_admin_tickets(
    user: models.User = Depends(require_roles(["admin"])),
    db: Session = Depends(get_db)
):
    tickets = db.query(models.SupportTicket).all()
    
    res = []
    for t in tickets:
        order_details = None
        if t.order:
            order_details = {
                "id": t.order.id,
                "status": t.order.status,
                "total": t.order.total,
                "placed_at": t.order.placed_at.strftime("%Y-%m-%d %H:%M:%S")
            }
        res.append({
            "id": t.id,
            "category": t.category,
            "status": t.status,
            "user_name": t.user.name,
            "order": order_details,
            "created_at": t.created_at.strftime("%Y-%m-%d %H:%M:%S")
        })
    return res
