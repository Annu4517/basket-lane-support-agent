"""The refund rules. This is the only place that decides whether a refund may be offered to a person."""
from __future__ import annotations

from datetime import date


def owns(order: dict, customer: str) -> bool:
    """True when the order exists and belongs to the signed-in customer."""
    return str(order.get("customer_email", "")).strip().lower() == customer


def why_not_refundable(order: dict, amount: float, policy: dict) -> str | None:
    """The reason a refund of `amount` on the customer's own order is outside the policy, or None if it is inside."""
    if order.get("status") != "delivered" or not order.get("delivered_date"):
        return f"the order is not delivered yet (status: {order.get('status')})"
    age = (date.fromisoformat(policy["today"]) - date.fromisoformat(order["delivered_date"])).days
    if not 0 <= age <= policy["refund_days"]:
        return f"it was delivered {age} days ago and the refund window is {policy['refund_days']} days"
    if not amount > 0:
        return "the amount must be more than zero"
    if amount > order["amount_paid"]:
        return "the amount is more than was paid"
    if amount > policy["manager_limit"]:
        return "the amount is above the limit and needs a manager"
    return None
