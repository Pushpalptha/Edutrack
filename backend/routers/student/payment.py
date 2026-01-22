from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import Payment
from schemas import PaymentCreate, Payment as PaymentSchema, PaymentUpdate

router = APIRouter()

@router.get("/", response_model=List[PaymentSchema])
def get_payments(student_name: str = None, db: Session = Depends(get_db)):
    query = db.query(Payment)
    if student_name:
        query = query.filter(Payment.student_name == student_name)
    return query.all()

@router.post("/", response_model=PaymentSchema)
def create_payment(payment: PaymentCreate, db: Session = Depends(get_db)):
    db_payment = Payment(
        invoice_number=payment.invoice_number,
        description=payment.description,
        amount=payment.amount,
        due_date=payment.due_date,
        student_name=payment.student_name,
        status=payment.status,
        payment_date=payment.payment_date,
        receipt_url=payment.receipt_url
    )
    db.add(db_payment)
    db.commit()
    db.refresh(db_payment)
    return db_payment

@router.put("/{payment_id}", response_model=PaymentSchema)
async def update_payment_status(payment_id: int, payment_update: PaymentUpdate, db: Session = Depends(get_db)):
    db_payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not db_payment:
        raise HTTPException(status_code=404, detail="Payment record not found")
    
    if payment_update.status:
        db_payment.status = payment_update.status
    if payment_update.payment_date:
        db_payment.payment_date = payment_update.payment_date
    if payment_update.receipt_url:
        db_payment.receipt_url = payment_update.receipt_url
        
    db.commit()
    db.refresh(db_payment)

    # --- NOTIFICATION LOGIC ---
    try:
        from utils.notifications import create_notification
        from models import User
        
        # Find user by name (assuming student_name matches User.name or login_id)
        # This is a bit brittle, ideally link by user_id
        target_user = db.query(User).filter(User.name == db_payment.student_name).first()
        if target_user:
            await create_notification(
                db=db,
                user_id=target_user.id,
                title="Payment Status Updated",
                message=f"Your payment for '{db_payment.description}' has been updated to '{db_payment.status}'.",
                notification_type="success" if db_payment.status.lower() == "paid" else "info"
            )
    except Exception as e:
        print(f"Failed to send payment notification: {e}")

    return db_payment

