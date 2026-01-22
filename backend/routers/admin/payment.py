from fastapi import APIRouter, Depends, HTTPException
from typing import List, Optional
from sqlalchemy.orm import Session
from database import get_db
from models import Payment, Student
from schemas import PaymentCreate, Payment as PaymentSchema, PaymentUpdate

router = APIRouter(
    prefix="/admin/payments",
    tags=["Admin Payments"],
)

@router.get("/", response_model=List[PaymentSchema])
def list_payments(
    skip: int = 0, 
    limit: int = 100, 
    student_id: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Payment)
    if student_id:
        query = query.filter(Payment.student_id == student_id)
    return query.offset(skip).limit(limit).all()

@router.post("/", response_model=PaymentSchema)
def create_payment(payment_in: PaymentCreate, db: Session = Depends(get_db)):
    # Verify student exists if student_id provided
    student = db.query(Student).filter(Student.roll_no == payment_in.student_id).first()
    
    db_payment = Payment(
        description=payment_in.description,
        amount=payment_in.amount,
        dueDate=payment_in.due_date or payment_in.dueDate,
        status=payment_in.status,
        student_id=payment_in.student_id,
        student_name=payment_in.student_name or (f"{student.first_name} {student.last_name}" if student else "Unknown"),
        invoice_number=payment_in.invoice_number,
        payment_date=payment_in.payment_date,
        receipt_url=payment_in.receipt_url
    )
    db.add(db_payment)
    db.commit()
    db.refresh(db_payment)
    return db_payment

@router.get("/{payment_id}", response_model=PaymentSchema)
def get_payment(payment_id: int, db: Session = Depends(get_db)):
    db_payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not db_payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    return db_payment

@router.put("/{payment_id}", response_model=PaymentSchema)
def update_payment(payment_id: int, payment_update: PaymentUpdate, db: Session = Depends(get_db)):
    db_payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not db_payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    update_data = payment_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_payment, key, value)
        
    db.commit()
    db.refresh(db_payment)
    return db_payment

@router.delete("/{payment_id}")
def delete_payment(payment_id: int, db: Session = Depends(get_db)):
    db_payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not db_payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    db.delete(db_payment)
    db.commit()
    return {"message": "Payment deleted successfully"}
