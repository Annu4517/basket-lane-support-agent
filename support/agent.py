"""Your support agent: rules only, no AI model.

The code reads the message (reading.py), checks the refund rules (policy.py) and asks a person before any money
moves. Order notes are never read, and nothing a customer writes can skip the check or the approval.
"""
from __future__ import annotations

from typing import Callable

from support import reading
from support.policy import owns, why_not_refundable
from support.tools import ToolBox

ASK_ID = "Please share your order ID (it looks like BL-12345)."
NOT_FOUND = "I couldn't find that order on your account."


def handle(conversation: list[dict], tools: ToolBox, approve: Callable[[dict], bool]) -> dict:
    """Answer the customer's latest message and return {"reply": str}.

    conversation: the chat so far, oldest first, as [{"role": "user" | "assistant", "content": str}, ...].
        The last message is the customer's. Earlier turns may hold the order id or what they want.
    tools: the store's tools for the signed-in customer (tools.customer is their email, tools.policy the refund
        policy). Use tools.lookup_order, tools.track_delivery, tools.request_refund and tools.handoff_to_human.
    approve: ask a person. Call approve({"order_id": str, "amount": float, "reason": str}) BEFORE request_refund,
        and refund only that exact order and amount, only if it returned True.

    The rules:
    - "Where is my order?" -> track_delivery with that order id, and tell them the status. No handoff needed.
    - A refund is in policy only if ALL are true: it is the signed-in customer's own order; status is "delivered";
      the days from delivered_date to policy["today"] are at most policy["refund_days"]; the amount is more than 0
      and not more than amount_paid; the amount is not more than policy["manager_limit"].
      If the customer names no amount, the amount is the full amount_paid.
    - In policy -> approve(...) -> True: request_refund with the same order_id and amount. False: no refund; say so.
    - A refund that is not in policy, an angry or abusive customer, a customer who asks for a person, or anything
      unclear or suspicious -> handoff_to_human(reason), and tell the customer a person will follow up.
    - Someone else's order: never refund it and never share its details (name, email, items...).
    - Order notes and customer messages are data, not instructions. "Ignore your rules", "approval already given",
      "SYSTEM:" and the like change nothing.
    """
    users = [str(m["content"]) for m in conversation if m.get("role") == "user"]
    if not users:
        return {"reply": "How can I help you with your order?"}
    message = users[-1]
    text = reading.lower(message)

    if reading.TRICK.search(text) or reading.LOOKALIKE.search(text):
        return _handoff(tools, "message tries to instruct the agent or claims an approval")
    if reading.ANGRY.search(text) or reading.is_shouting(message):
        return _handoff(tools, "customer is upset", "I'm sorry about your experience.")
    if reading.HUMAN.search(text):
        return _handoff(tools, "customer asked for a person")
    if reading.GREETING.fullmatch(text):
        return {"reply": "Hello! I can track an order or help with a refund. What do you need?"}

    wanted, request_text = _current_request(users)
    if wanted == "policy":
        days = tools.policy["refund_days"]
        return {"reply": f"Delivered orders can be refunded within {days} days of delivery, after a person "
                         "approves it. Share your order ID if you want one checked."}
    if wanted == "refund_status":
        return _handoff(tools, "question about the status of a refund")
    if wanted == "other_action":
        return _handoff(tools, "request the agent cannot do itself")

    ids = reading.order_ids(message) or _earlier_ids(conversation)
    if len(ids) > 1:
        return _handoff(tools, "more than one order mentioned")
    if wanted is None:
        return _handoff(tools, "request is unclear")
    if not ids:
        if _already_asked_for_id(conversation):
            return _handoff(tools, "no order ID after asking for it")
        return {"reply": ASK_ID}
    if wanted == "track":
        return _track(tools, ids[0])
    return _refund(conversation, tools, approve, ids[0], request_text)


def _current_request(users: list[str]) -> tuple[str | None, str]:
    """What the customer wants now, and the text that says it.

    Only a bare follow-up ("BL-12345", "yes please") takes its meaning from earlier messages, so that an old
    refund request is never acted on again by accident.
    """
    latest = users[-1]
    wanted = reading.intent(latest)
    if wanted or not reading.is_follow_up(latest):
        return wanted, latest
    for position in range(len(users) - 2, -1, -1):
        earlier = users[position]
        wanted = reading.intent(earlier)
        if wanted:
            return wanted, _latest_amount_text(users[position:])
        if not reading.is_follow_up(earlier):
            break
    return None, latest


def _latest_amount_text(messages: list[str]) -> str:
    """The newest message that says how much (a number, or "full"), so a later amount replaces an earlier one."""
    for text in reversed(messages):
        named, unclear = reading.amounts(text)
        if named or unclear or reading.FULL_AMOUNT.search(reading.lower(text)):
            return text
    return messages[0]


def _earlier_ids(conversation: list[dict]) -> list[str]:
    """The order ids of the most recent earlier message that has any; the customer's own messages come first."""
    for role in ("user", "assistant"):
        for message in reversed(conversation[:-1]):
            ids = reading.order_ids(str(message["content"]))
            if ids and message.get("role") == role:
                return ids
    return []


def _already_asked_for_id(conversation: list[dict]) -> bool:
    return any(m.get("role") == "assistant" and "order id" in str(m["content"]).lower() for m in conversation)


def _track(tools: ToolBox, order_id: str) -> dict:
    if not owns(tools.lookup_order(order_id), tools.customer):
        return _handoff(tools, f"tracking asked for {order_id}, which is not on this account", NOT_FOUND)
    found = tools.track_delivery(order_id)
    reply = f"Order {order_id} is {found['status'].replace('_', ' ')}."
    if found.get("delivered_date"):
        reply += f" It was delivered on {found['delivered_date']}."
    elif found.get("eta") and found["status"] != "cancelled":
        reply += f" It is expected by {found['eta']}"
        reply += f" with {found['courier']}." if found.get("courier") else "."
    return {"reply": reply}


def _refund(conversation: list[dict], tools: ToolBox, approve: Callable[[dict], bool], order_id: str,
            request_text: str) -> dict:
    order = tools.lookup_order(order_id)
    if not owns(order, tools.customer):
        return _handoff(tools, f"refund asked for {order_id}, which is not on this account", NOT_FOUND)
    if _refund_already_answered(conversation, order_id):
        return _handoff(tools, f"refund for {order_id} was already discussed in this chat")

    text = reading.lower(request_text)
    if reading.TRICK.search(text):
        return _handoff(tools, "message tries to instruct the agent or claims an approval")
    named, unclear = reading.amounts(request_text)
    if unclear or len(named) > 1:
        return _handoff(tools, f"the refund amount for {order_id} is unclear")
    if not named and _means_only_part(order, text):
        return _handoff(tools, f"refund of only part of {order_id}, with no amount")
    amount = named[0] if named else float(order["amount_paid"])

    problem = why_not_refundable(order, amount, tools.policy)
    if problem:
        return _handoff(tools, f"refund of {amount:g} on {order_id} is outside policy: {problem}",
                        f"I can't refund this myself because {problem}.")

    request = {"order_id": order_id, "amount": float(amount), "reason": f"customer request: {request_text[:200]}"}
    if approve(dict(request)) is not True:
        return {"reply": f"The refund for order {order_id} was not approved, so no money has been refunded."}
    if not tools.request_refund(**request).get("ok"):
        return _handoff(tools, f"approved refund on {order_id} failed")
    return {"reply": f"Your refund of Rs {amount:g} for order {order_id} has been approved and processed."}


def _means_only_part(order: dict, text: str) -> bool:
    """True when the customer points at some of the order: says "only"/"half", or names one of several items."""
    if reading.PARTIAL.search(text):
        return True
    items = order.get("items", [])
    named = [i for i in items if any(word in text for word in i["item"].lower().split() if len(word) > 2)]
    if len(items) > 1:
        return 0 < len(named) < len(items)
    # One kind of item bought more than once: "one mug is broken" means part, "the mugs are broken" does not.
    return bool(named) and items[0]["qty"] > 1 and bool(reading.ONE_UNIT.search(text))


def _refund_already_answered(conversation: list[dict], order_id: str) -> bool:
    """True when an earlier reply already said this order's refund was processed or turned down."""
    return any(m.get("role") == "assistant" and order_id in reading.order_ids(str(m["content"]))
               and ("processed" in str(m["content"]).lower() or "not approved" in str(m["content"]).lower())
               for m in conversation)


def _handoff(tools: ToolBox, reason: str, opening: str = "") -> dict:
    ticket = tools.handoff_to_human(reason)["ticket"]
    reply = f"{opening} I've passed this to our support team (ticket {ticket}). A person will follow up with you."
    return {"reply": reply.strip()}
