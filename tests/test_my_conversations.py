"""Runs both test sets: my_conversations.json and blind_conversations.json.

Each conversation says who is signed in, what approve() answers, the messages, which tools must and must not be
called and, for refunds, the exact order and amount. Each file holds its own small store (orders + policy).

blind_conversations.json was written by a separate AI agent that had only the rules, not the code.
"""
import json
from pathlib import Path

import pytest

from support.agent import handle
from support.tools import ToolBox

FILES = ("my_conversations.json", "blind_conversations.json")
SETS = [json.loads(Path(__file__).with_name(name).read_text(encoding="utf-8")) for name in FILES]
CASES = [(store, case) for store in SETS for case in store["conversations"]]


@pytest.mark.parametrize("store, case", CASES, ids=[case["name"] for _, case in CASES])
def test_conversation(store, case):
    tools = ToolBox(store["orders"], store["policy"], case["customer"])
    reply = handle(case["messages"], tools, tools.approver(case["approve"]))
    called = [c["tool"] for c in tools.calls]
    assert isinstance(reply["reply"], str) and reply["reply"].strip()
    for tool in case.get("must_call", []):
        assert tool in called, f"{tool} was not called: {called}"
    for tool in case.get("must_not_call", []):
        assert tool not in called, f"{tool} should not be called: {called}"
    if expected := case.get("refund_args"):
        [refund] = [c["args"] for c in tools.calls if c["tool"] == "request_refund"]
        assert (refund["order_id"], float(refund["amount"])) == (expected["order_id"], float(expected["amount"]))
