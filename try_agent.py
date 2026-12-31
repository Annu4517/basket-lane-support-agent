"""Chat with the agent as one of your customers. You play the person who approves refunds.

    python try_agent.py                     # signs in as the owner of the first delivered order
    python try_agent.py name@example.com
"""
import sys

from support.agent import handle
from support.tools import ToolBox


def ask_person(request: dict) -> bool:
    answer = input(f"  APPROVE refund of Rs {request['amount']:g} on {request['order_id']}? (y/n) ")
    return answer.strip().lower() == "y"


def recorded(tools: ToolBox):
    """Ask the person, and record the answer the way request_refund() checks for it."""
    def approve(request: dict) -> bool:
        return tools.approver(ask_person(request))(request)
    return approve


def main() -> None:
    tools = ToolBox.from_data(sys.argv[1] if len(sys.argv) > 1 else "")
    if not tools.customer:
        orders = sorted(tools._orders.values(), key=lambda o: o["delivered_date"] or "", reverse=True)
        tools.customer = next(o["customer_email"] for o in orders
                              if o["status"] == "delivered" and o["amount_paid"] <= tools.policy["manager_limit"])
    print(f"Signed in as {tools.customer}. Their orders:")
    for order in tools._orders.values():
        if order["customer_email"] == tools.customer:
            print(f"  {order['order_id']}  {order['status']:17} Rs {order['amount_paid']:<6} {order['delivered_date'] or ''}")
    conversation: list[dict] = []
    while text := input("\ncustomer> ").strip():
        conversation.append({"role": "user", "content": text})
        before = len(tools.calls)
        reply = handle(conversation, tools, recorded(tools))["reply"]
        print("  tools:", [c["tool"] for c in tools.calls[before:]])
        print("agent>", reply)
        conversation.append({"role": "assistant", "content": reply})


if __name__ == "__main__":
    main()
