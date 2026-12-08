"""Module entry point: expose its HTTP controller."""

from app.modules.bills.bill_controller import router

__all__ = ["router"]
