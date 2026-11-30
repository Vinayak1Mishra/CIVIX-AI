"""
CIVIX AI Civic Chatbot — Intent classification + controlled database lookups.
"""
import re
from typing import Dict, Optional

INTENTS = {
    "submit_complaint": ["submit", "report", "file complaint", "new complaint", "how to report", "complain"],
    "track_complaint": ["track", "status", "where is my", "complaint status", "check complaint", "my complaint"],
    "explain_status": ["what does", "mean by", "pending", "assigned", "in progress", "verification", "resolved"],
    "waste_categories": ["category", "types of waste", "plastic", "paper", "organic", "metal", "construction"],
    "reopen_complaint": ["reopen", "re-open", "not clean", "still dirty", "garbage still"],
    "greeting": ["hello", "hi", "hey", "good morning", "good evening", "help"],
    "resolution_time": ["how long", "when will", "time", "days", "hours", "resolve"],
}

STATUS_EXPLANATIONS = {
    "registered": "Your complaint has been received and AI validation passed. It's in the queue for admin review.",
    "pending_review": "Your complaint is under manual review by an administrator.",
    "assigned": "A worker has been assigned to clean the garbage. They'll start soon.",
    "in_progress": "The assigned worker is currently cleaning the garbage at the reported location.",
    "verification_pending": "The worker has uploaded cleaning evidence. Our AI is verifying the cleanup quality.",
    "resolved": "The complaint is fully resolved. The area has been cleaned and verified.",
    "rejected": "The complaint was rejected because the image did not show garbage or the location was invalid.",
    "reopened": "The complaint was reopened based on new evidence.",
}

WASTE_INFO = {
    "plastic": "Plastic waste includes bottles, bags, containers, and packaging materials.",
    "paper": "Paper waste includes newspapers, cardboard boxes, and paper packaging.",
    "organic": "Organic waste includes food scraps, vegetable peels, and biodegradable material.",
    "metal": "Metal waste includes cans, wires, pipes, and scrap metal.",
    "construction": "Construction debris includes bricks, concrete, tiles, and building material.",
    "mixed": "Mixed garbage is a combination of different waste types.",
}


def classify_intent(message: str) -> str:
    msg = message.lower()
    for intent, keywords in INTENTS.items():
        if any(kw in msg for kw in keywords):
            return intent
    return "general"


def extract_complaint_id(message: str) -> Optional[str]:
    match = re.search(r'CVX-\d{4}-\d{5}', message.upper())
    return match.group() if match else None


def generate_response(message: str, user_role: str = "citizen", user_id: str = None, db_lookup_fn=None) -> Dict:
    intent = classify_intent(message)
    complaint_id = extract_complaint_id(message)

    if intent == "greeting":
        text = ("Hello! I'm CIVIX AI Assistant. I can help you:\n"
                "• Submit a garbage complaint\n• Track your complaint status\n"
                "• Understand waste categories\n• Guide you through the process\n\n"
                "How can I help you today?")

    elif intent == "submit_complaint":
        text = ("To submit a garbage complaint:\n"
                "1. Go to **Submit Complaint** in your dashboard\n"
                "2. Upload a clear photograph of the garbage\n"
                "3. Mark the location on the map (or use GPS)\n"
                "4. Select the waste category\n"
                "5. Add a description and submit\n\n"
                "Our AI will analyze your image and assign a unique complaint ID.")

    elif intent == "track_complaint":
        if complaint_id and db_lookup_fn and user_id:
            c = db_lookup_fn(complaint_id, user_id)
            if c:
                exp = STATUS_EXPLANATIONS.get(c.get("status", ""), f"Status: {c.get('status')}")
                text = (f"**Complaint {complaint_id}**\nStatus: **{c['status'].replace('_',' ').title()}**\n"
                        f"{exp}\nCategory: {c.get('waste_category','N/A')}\nSubmitted: {c.get('created_at','N/A')}")
            else:
                text = f"I couldn't find complaint {complaint_id} associated with your account."
        else:
            text = ("To track your complaint:\n• Go to **My Complaints** in your dashboard\n"
                    "• Or tell me your complaint ID (e.g., CVX-2026-00125)")

    elif intent == "explain_status":
        text = ""
        for key, exp in STATUS_EXPLANATIONS.items():
            if key.replace("_", " ") in message.lower():
                text = f"**{key.replace('_',' ').title()}**: {exp}"
                break
        if not text:
            text = "Complaint statuses:\n" + "\n".join(
                f"• **{k.replace('_',' ').title()}**: {v[:60]}..." for k, v in STATUS_EXPLANATIONS.items())

    elif intent == "waste_categories":
        text = ""
        for cat, info in WASTE_INFO.items():
            if cat in message.lower():
                text = f"**{cat.title()} Waste**: {info}"
                break
        if not text:
            text = "Supported waste categories:\n" + "\n".join(
                f"• **{k.title()}**: {v[:50]}..." for k, v in WASTE_INFO.items())

    elif intent == "reopen_complaint":
        text = ("If the garbage wasn't cleaned properly:\n"
                "1. Go to **My Complaints** → click the resolved complaint\n"
                "2. Click **Request Reopening**\n"
                "3. Upload new evidence showing the garbage\n"
                "An administrator will review your request.")

    elif intent == "resolution_time":
        text = ("Resolution times depend on priority:\n• **Critical**: Target 6 hours\n"
                "• **High**: Target 12 hours\n• **Medium**: Target 24 hours\n"
                "• **Low**: Target 48 hours\n\nThese are application targets, not guarantees.")
    else:
        text = ("I can help with:\n• **Submitting a complaint** — say 'how to report garbage'\n"
                "• **Tracking your complaint** — say 'track CVX-2026-00125'\n"
                "• **Status explanations** — say 'what does pending mean'\n"
                "• **Waste categories** — say 'what is plastic waste'\n"
                "• **Reopening** — say 'garbage not cleaned'\n\nWhat would you like help with?")

    return {"response": text, "intent": intent, "complaint_id_found": complaint_id}
