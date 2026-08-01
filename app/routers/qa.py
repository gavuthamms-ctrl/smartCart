from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.orm import Session
from ..database import get_db
from .. import models
from .auth import get_current_user, get_or_create_session_id

router = APIRouter(prefix="/api/qa", tags=["qa"])

@router.get("/product/{product_id}")
def get_product_qa(product_id: int, db: Session = Depends(get_db)):
    questions = db.query(models.ProductQuestion).filter(
        models.ProductQuestion.product_id == product_id,
        models.ProductQuestion.status == "visible"
    ).all()
    
    qa_list = []
    for q in questions:
        answers = []
        for a in q.answers:
            if a.status == "visible":
                answers.append({
                    "id": a.id,
                    "answer_text": a.answer_text,
                    "author_name": a.user.name if a.user else "Anonymous",
                    "is_seller_answer": a.is_seller_answer,
                    "upvotes": a.upvotes,
                    "created_at": a.created_at.strftime("%b %d, %Y")
                })
        # Sort answers so that seller answers or most upvoted ones rise to the top
        answers.sort(key=lambda x: (x["is_seller_answer"], x["upvotes"]), reverse=True)

        qa_list.append({
            "id": q.id,
            "question_text": q.question_text,
            "author_name": q.user.name if q.user else "Anonymous",
            "created_at": q.created_at.strftime("%b %d, %Y"),
            "answers": answers
        })
    return qa_list

@router.post("/product/{product_id}/question")
def ask_question(
    product_id: int,
    question_text: str = Body(..., embed=True),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to ask a question")
    if not question_text or not question_text.strip():
        raise HTTPException(status_code=400, detail="Question text cannot be empty")
        
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")

    new_question = models.ProductQuestion(
        product_id=product_id,
        user_id=user.id,
        question_text=question_text.strip(),
        status="visible"
    )
    db.add(new_question)
    db.commit()
    db.refresh(new_question)
    return {
        "status": "success",
        "question": {
            "id": new_question.id,
            "question_text": new_question.question_text,
            "author_name": user.name,
            "created_at": new_question.created_at.strftime("%b %d, %Y")
        }
    }

@router.post("/question/{question_id}/answer")
def answer_question(
    question_id: int,
    answer_text: str = Body(..., embed=True),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user)
):
    if not user:
        raise HTTPException(status_code=401, detail="Please log in to post an answer")
    if not answer_text or not answer_text.strip():
        raise HTTPException(status_code=400, detail="Answer text cannot be empty")

    q = db.query(models.ProductQuestion).filter(models.ProductQuestion.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    # Mark as seller answer if role is admin
    is_seller = (user.role == "admin" or user.role == "supplier")

    new_answer = models.ProductAnswer(
        question_id=question_id,
        user_id=user.id,
        answer_text=answer_text.strip(),
        is_seller_answer=is_seller,
        upvotes=0,
        status="visible"
    )
    db.add(new_answer)
    db.commit()
    db.refresh(new_answer)
    return {
        "status": "success",
        "answer": {
            "id": new_answer.id,
            "answer_text": new_answer.answer_text,
            "author_name": user.name,
            "is_seller_answer": new_answer.is_seller_answer,
            "upvotes": new_answer.upvotes,
            "created_at": new_answer.created_at.strftime("%b %d, %Y")
        }
    }

@router.post("/answer/{answer_id}/upvote")
def upvote_answer(
    answer_id: int,
    db: Session = Depends(get_db),
    user = Depends(get_current_user),
    session_id: str = Depends(get_or_create_session_id)
):
    answer = db.query(models.ProductAnswer).filter(models.ProductAnswer.id == answer_id).first()
    if not answer:
        raise HTTPException(status_code=404, detail="Answer not found")

    # Check duplicate upvote
    existing = None
    if user:
        existing = db.query(models.AnswerUpvote).filter(
            models.AnswerUpvote.answer_id == answer_id,
            (models.AnswerUpvote.user_id == user.id) | (models.AnswerUpvote.session_id == session_id)
        ).first()
    else:
        existing = db.query(models.AnswerUpvote).filter(
            models.AnswerUpvote.answer_id == answer_id,
            models.AnswerUpvote.session_id == session_id
        ).first()

    if existing:
        return {"status": "already_upvoted", "upvotes": answer.upvotes}

    # Record upvote and increment
    upvote = models.AnswerUpvote(
        answer_id=answer_id,
        user_id=user.id if user else None,
        session_id=session_id
    )
    db.add(upvote)
    answer.upvotes += 1
    db.commit()
    return {"status": "success", "upvotes": answer.upvotes}

@router.post("/flag")
def flag_qa_item(
    item_type: str = Body(..., embed=True),
    item_id: int = Body(..., embed=True),
    db: Session = Depends(get_db)
):
    if item_type == "question":
        item = db.query(models.ProductQuestion).filter(models.ProductQuestion.id == item_id).first()
    elif item_type == "answer":
        item = db.query(models.ProductAnswer).filter(models.ProductAnswer.id == item_id).first()
    else:
        raise HTTPException(status_code=400, detail="Invalid item type")

    if not item:
        raise HTTPException(status_code=404, detail="Q&A item not found")

    item.status = "flagged"
    db.commit()
    return {"status": "success", "message": "Content successfully flagged for moderation review"}
