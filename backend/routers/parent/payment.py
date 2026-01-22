from fastapi import APIRouter, HTTPException, Response, Depends
from typing import List
from datetime import datetime
from sqlalchemy.orm import Session
from database import get_db
import models
import schemas
import os

router = APIRouter(tags=["Payment"])

# Mock Razorpay keys for now, should be in .env in production
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID", "YOUR_KEY_ID")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "YOUR_KEY_SECRET")

@router.post("/verify-payment")
def verify_payment(request: schemas.VerifyPaymentRequest, db: Session = Depends(get_db)):
    try:
        # Mock verification for now
        if RAZORPAY_KEY_ID == "YOUR_KEY_ID" or request.razorpay_order_id.startswith("order_mock"):
            # In a real app, you'd use razorpay_client.utility.verify_payment_signature
            pass 
        
        # If verification successful, update fee status if fee_id is present
        if request.fee_id:
            fee = db.query(models.StudentFee).filter(models.StudentFee.id == request.fee_id).first()
            if fee and fee.status != "Paid":
                fee.status = "Paid"
                
                # Generate Invoice ID (format: INV-FEE-ID)
                new_inv_id = f"INV-{fee.id}"
                fee.invoice_id = new_inv_id
                db.commit()

        return {"status": "success", "message": "Payment verified"}
        
    except Exception as e:
        print(f"Error verifying payment: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/student/fees", response_model=List[schemas.StudentFee])
def get_student_fees(student_id: str = None, db: Session = Depends(get_db)):
    """Returns a list of student fees."""
    # Default to S004 if not provided (matching project's test user)
    target_student_id = student_id or "S004"
    fees = db.query(models.StudentFee).filter(models.StudentFee.student_id == target_student_id).all()
    
    if not fees:
        # Seed mock fees if none exist for this student
        mocks = [
             {
                "id": "FEE-001",
                "student_id": target_student_id,
                "type": "Tuition Fee",
                "amount": "15,000",
                "due_date": "Jan 10, 2026",
                "status": "Pending",
                "description": "Tuition fee for Term 1"
            },
            {
                "id": "FEE-002",
                "student_id": target_student_id,
                "type": "Transport Fee",
                "amount": "5,000",
                "due_date": "Jan 10, 2026",
                "status": "Pending",
                "description": "Bus transport for Term 1"
            },
            {
                "id": "FEE-003",
                "student_id": target_student_id,
                "type": "Exam Fee",
                "amount": "2,000",
                "due_date": "Dec 15, 2025",
                "status": "Paid",
                "description": "Final Term Exams",
                "invoice_id": "INV-FEE-003"
            }
        ]
        for m in mocks:
            fee = models.StudentFee(
                id=m["id"],
                student_id=m["student_id"],
                type=m["type"],
                amount=m["amount"],
                due_date=m["due_date"],
                status=m["status"],
                description=m["description"],
                invoice_id=m.get("invoice_id")
            )
            db.add(fee)
        db.commit()
        fees = db.query(models.StudentFee).filter(models.StudentFee.student_id == target_student_id).all()

    # Map to schema (handling camelCase vs snake_case for frontend)
    result = []
    for f in fees:
        result.append({
            "id": f.id,
            "student_id": f.student_id,
            "type": f.type,
            "amount": f.amount,
            "dueDate": f.due_date,
            "status": f.status,
            "description": f.description,
            "invoice_id": f.invoice_id
        })
    return result

@router.post("/student/fees/pay")
def pay_student_fee(request: schemas.FeePaymentRequest, db: Session = Depends(get_db)):
    """Processes payment for a specific student fee."""
    fee = db.query(models.StudentFee).filter(models.StudentFee.id == request.fee_id).first()
    
    if not fee:
        raise HTTPException(status_code=404, detail="Fee not found")
    
    if fee.status == "Paid":
        raise HTTPException(status_code=400, detail="Fee is already paid")
    
    # Update fee status
    fee.status = "Paid"
    
    # Generate Invoice ID
    fee.invoice_id = f"INV-{fee.id}"
    
    db.commit()
    
    return {
        "message": "Fee paid successfully",
        "fee_id": fee.id,
        "status": "Paid",
        "invoice_id": fee.invoice_id
    }

@router.get("/invoices/{invoice_id}/download")
def download_invoice(invoice_id: str, db: Session = Depends(get_db)):
    """Generates a text file for the invoice and returns it as a downloadable attachment.
    """
    fee = db.query(models.StudentFee).filter(models.StudentFee.invoice_id == invoice_id).first()
    
    if not fee:
        raise HTTPException(status_code=404, detail="Invoice not found")
        
    content = f"""INVOICE {invoice_id}
Date: {datetime.now().strftime("%b %d, %Y")}
Fee Type: {fee.type}
Description: {fee.description}
Amount Paid: {fee.amount}
Status: {fee.status}
Student ID: {fee.student_id}

----------------------------------------
Thank you for your payment!
"""
    return Response(content=content, media_type="text/plain", headers={
        "Content-Disposition": f"attachment; filename={invoice_id}.txt"
    })

