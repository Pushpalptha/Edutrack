from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from sqlalchemy.orm import Session
from database import get_db
from pydantic import BaseModel

router = APIRouter(
    prefix="/finance",
    tags=["Admin Finance"],
)

# --- Schemas ---
class SubscriptionPlan(BaseModel):
    title: str
    price: str
    interval: string
    features: List[str]
    isPopular: Optional[bool] = False

class Invoice(BaseModel):
    id: int
    invoice_number: str
    student_id: Optional[int] = None
    amount: float
    status: str
    due_date: str

class PurchaseRequest(BaseModel):
    plan_name: Optional[str] = None
    billing_cycle: Optional[str] = None
    amount: float

# --- Endpoints ---

@router.get("/plan")
def get_current_plan():
    return {
        "name": "Pro Plan",
        "tokensUsed": 4500,
        "tokensLimit": 10000,
        "renewalDate": "Oct 12, 2025"
    }

@router.get("/invoices")
def get_invoices():
    return [
        {"id": 1, "invoice_number": "INV-2025-001", "amount": 2999, "status": "Paid", "due_date": "2025-01-10"},
        {"id": 2, "invoice_number": "INV-2025-002", "amount": 2999, "status": "Pending", "due_date": "2025-02-10"},
        {"id": 3, "invoice_number": "INV-2024-045", "amount": 500, "status": "Paid", "due_date": "2024-12-15"},
    ]

@router.get("/subscription-plans")
def get_subscription_plans(billing_cycle: str = Query("monthly")):
    if billing_cycle == "monthly":
        return [
            { "title": "Starter", "price": "₹0", "interval": "mo", "features": ["1 Admin", "100 Students", "Basic Reports"] },
            { "title": "Pro", "price": "₹2999", "interval": "mo", "features": ["5 Admins", "1000 Students", "Advanced Analytics"], "isPopular": True },
            { "title": "Enterprise", "price": "Custom", "interval": "yr", "features": ["Unlimited Admins", "Unlimited Students", "Dedicated Support"] }
        ]
    else:
        return [
            { "title": "Starter", "price": "₹0", "interval": "yr", "features": ["1 Admin", "100 Students", "Basic Reports"] },
            { "title": "Pro", "price": "₹29999", "interval": "yr", "features": ["5 Admins", "1000 Students", "Advanced Analytics"], "isPopular": True },
            { "title": "Enterprise", "price": "Custom", "interval": "yr", "features": ["Unlimited Admins", "Unlimited Students", "Dedicated Support"] }
        ]

@router.post("/subscription/purchase")
def purchase_subscription(request: PurchaseRequest):
    return {"message": f"Successfully purchased {request.plan_name or 'tokens'}", "status": "success"}

@router.post("/tokens/purchase")
def purchase_tokens(request: PurchaseRequest):
    return {"message": f"Successfully purchased tokens worth ₹{request.amount}", "status": "success"}

@router.get("/revenue/stats")
def get_revenue_stats():
    return {
        "monthly_revenue": 125000,
        "yearly_revenue": 1500000,
        "active_subscriptions": 450,
        "pending_invoices": 12
    }

@router.get("/invoices/{id}/download")
def download_invoice(id: int):
    # Mock download, could return a PDF file in real scenario
    return {"message": "Download link generated", "url": f"http://example.com/invoice_{id}.pdf"}
