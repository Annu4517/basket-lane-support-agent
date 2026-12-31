Basket Lane support agent

A customer support agent for a made-up online store, built for Level 5 of the AZ4C campus assignment. It tracks orders, handles simple refunds and passes everything else to a person. It never moves money without a person's approval.

How it works
Tracking: checks that the order belongs to the signed-in customer, then reports its status.
Refunds: code checks the policy (own order, delivered, within the refund window, amount and manager limit), asks a person to approve that exact order and amount, and refunds only after a yes.
Handoff: out-of-policy, angry, unclear or suspicious requests go to a person.
Prompt injection: order notes are never read, and messages cannot skip the checks or the approval.

The agent uses rules only, with no AI model. RESEARCH.md explains why, and lists the attacks it does not detect.

Project layout
Path	Contents
support/agent.py	handle(), which answers each message
support/reading.py	Finds order ids, amounts and intent in English and Hinglish
support/policy.py	The refund rules
support/tools.py	The store's tools, from the starter pack (unchanged)
tests/	Sample tests and two sets of test conversations
try_agent.py	Interactive demo
llm.py	Model client from the starter pack (not used)
How to run

Needs Python 3.10 or newer. data/generate.py creates the store data, which is not stored in the repository.

bash
pip install -r requirements.txt
python data/generate.py --me <email address>
python -m pytest        # 104 tests
python try_agent.py     # interactive demo; approval requests are answered y or n
Results

On 60 conversations written by a separate AI agent from the rules alone, the first run passed 52. All 8 misses were unnecessary handoffs. All 60 pass after fixes, so that set is no longer an unseen test.

Challenges
Deciding what a short reply means: "BL-12345" continues the earlier request, but a bare "no" must not.
Treating "I don't want a refund" as a refusal without doing the same to "not as described, refund it".
Recognising when only part of an order is meant.
Possible improvements

Let a model label each message (intent, anger, trickery) while code still makes the decision, allow it only to make the agent more careful, test it with repeated runs, and add Hindi script.

Use of AI tools

I used Claude, an AI tool by Anthropic. I gave it the starter pack and my email address, and it wrote the agent, the tests, RESEARCH.md and this README. A second Claude agent wrote tests/blind_conversations.json from the rules only. The starter pack included data/generate.py; the agent was designed from the rules and does not depend on that file's note texts.
