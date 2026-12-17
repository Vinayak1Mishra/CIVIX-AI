"""
CIVIX AI Civic Chatbot — Intent classification + controlled database lookups.

Each intent has weighted whole-word phrases; the intent with the highest score wins, so a
message such as "track my complaint" is not mistaken for "file a complaint".
"""
import re
from typing import Callable, Dict, Optional

INTENTS = {
    "track_complaint": {"track": 4, "tracking": 4, "where is my": 4, "complaint status": 4, "status of": 4,
                        "check complaint": 4, "check my": 3, "my complaint": 3, "my complaints": 4,
                        "my report": 3, "my reports": 4, "any update": 3, "update on": 3, "progress of": 3},
    "reopen_complaint": {"reopen": 5, "re-open": 5, "not clean": 5, "not cleaned": 6, "still dirty": 5,
                         "garbage still": 5, "still there": 4, "still not": 5, "came back": 4, "not resolved": 4},
    "resolution_time": {"how long": 5, "how many days": 5, "how many hours": 5, "when will": 5, "sla": 5,
                        "deadline": 4, "how much time": 5, "how fast": 4},
    "explain_status": {"what does": 3, "mean": 2, "meaning": 3, "explain status": 5, "statuses": 5,
                       "pending": 2, "assigned": 2, "in progress": 2, "verification": 2, "resolved": 2,
                       "registered": 2, "rejected": 3, "reopened": 2},
    "waste_categories": {"category": 4, "categories": 4, "types of waste": 5, "waste type": 5, "segregation": 5,
                         "segregate": 5, "plastic": 2, "paper": 2, "organic": 2, "metal": 2, "construction": 2,
                         "debris": 2, "e-waste": 4, "electronic": 2, "hazardous": 2, "mixed": 1,
                         "wet waste": 4, "dry waste": 4},
    "submit_complaint": {"submit": 4, "report garbage": 5, "report waste": 5, "how to report": 5,
                         "how do i report": 5, "file a complaint": 6, "file complaint": 6, "new complaint": 5,
                         "raise a complaint": 6, "register a complaint": 6, "report": 2, "complain": 3,
                         "upload": 2, "photo": 1},
    "photo_tips": {"photo tips": 6, "good photo": 5, "better photo": 5, "ai reject": 4, "not detected": 5,
                   "why was my photo": 6, "how does the ai": 5, "how does ai": 5, "yolo": 4},
    "thanks": {"thanks": 5, "thank you": 5, "thx": 5},
    "greeting": {"hello": 3, "hi": 3, "hey": 3, "namaste": 3, "good morning": 3, "good afternoon": 3,
                 "good evening": 3, "help": 1},
}

STATUS_EXPLANATIONS = {
    "registered": "Your complaint has been received and is in the queue for admin review.",
    "pending_review": "An administrator has checked your complaint and it is waiting for a worker.",
    "assigned": "A worker has been assigned to clean the garbage. They'll start soon.",
    "in_progress": "The assigned worker is currently cleaning the garbage at the reported location.",
    "verification_pending": "The worker has uploaded cleaning evidence. The AI has compared the photos and an administrator will confirm.",
    "resolved": "The complaint is fully resolved. The area has been cleaned and approved by an administrator.",
    "rejected": "The complaint was rejected, usually because the photo did not show garbage, or it was already reported.",
    "reopened": "The complaint was reopened because garbage was reported there again.",
}

WASTE_INFO = {
    "plastic": "Bottles, bags, containers and packaging. Rinse and keep dry so it can be recycled.",
    "paper": "Newspapers, cardboard boxes and paper packaging. Keep it dry and flat.",
    "organic": "Food scraps, vegetable peels and other biodegradable material. This is wet waste and can be composted.",
    "metal": "Cans, wires, pipes and scrap metal. Recyclable dry waste.",
    "construction": "Bricks, concrete, tiles and building material. It needs separate collection.",
    "electronic": "Old phones, chargers, batteries and appliances. Give it to an e-waste collection point.",
    "hazardous": "Chemicals, medical waste and paint. Do not touch it; report it and keep away.",
    "mixed": "A combination of different waste types dumped together.",
}

def _score(msg: str, phrases: Dict[str, int]) -> int:
    return sum(w for p, w in phrases.items() if re.search(rf"(?<!\w){re.escape(p)}(?!\w)", msg))


def extract_complaint_id(message: str) -> Optional[str]:
    match = re.search(r"CVX-\d{4}-\d{5,}", message.upper())
    return match.group() if match else None


def classify_intent(message: str) -> str:
    if extract_complaint_id(message):
        return "track_complaint"
    msg = " ".join(message.lower().split())
    scores = {intent: _score(msg, phrases) for intent, phrases in INTENTS.items()}
    best = max(scores, key=scores.get)  # ties go to the intent listed first
    return best if scores[best] > 0 else "general"


def _title(status: str) -> str:
    return status.replace("_", " ").title()


def generate_response(message: str, user_role: str = "citizen", user_id: str = None,
                      db_lookup_fn: Callable = None, db_recent_fn: Callable = None) -> Dict:
    intent = classify_intent(message)
    complaint_id = extract_complaint_id(message)
    low = message.lower()

    if intent == "greeting":
        text = ("Hello! I'm the CIVIX AI Assistant. I can help you:\n"
                "• Submit a garbage complaint\n• Track your complaint status\n"
                "• Understand waste categories\n• Reopen a complaint that was not cleaned\n\n"
                "How can I help you today?")

    elif intent == "thanks":
        text = "You're welcome! Thank you for helping keep the city clean."

    elif intent == "submit_complaint":
        text = ("To submit a garbage complaint:\n"
                "1. Open **Submit Complaint** in your dashboard\n"
                "2. Upload a clear photograph of the garbage\n"
                "3. Mark the location on the map (or use GPS)\n"
                "4. Select the waste category\n"
                "5. Add a description and submit\n\n"
                "The AI checks your photo and you get a complaint ID to track.")

    elif intent == "photo_tips":
        text = ("For the best AI result:\n• Stand 2 to 3 metres away and keep the garbage in the centre\n"
                "• Use daylight and hold the phone steady\n• Avoid people and vehicles in the frame\n\n"
                "If the AI is not sure, your complaint is **still accepted** and an officer checks it.")

    elif intent == "track_complaint":
        if complaint_id:
            c = db_lookup_fn(complaint_id, user_id) if db_lookup_fn and user_id else None
            if c:
                exp = STATUS_EXPLANATIONS.get(c.get("status", ""), "")
                text = f"**Complaint {complaint_id}**\nStatus: **{_title(c['status'])}**\n{exp}"
                if c.get("title"):
                    text += f"\nReport: {c['title']}"
                text += f"\nCategory: {(c.get('waste_category') or 'N/A').title()}"
                if c.get("submitted"):
                    text += f"\nSubmitted: {c['submitted']}"
                if c.get("deadline"):
                    text += f"\nTarget: {c['deadline']}"
            else:
                text = f"I couldn't find complaint {complaint_id} in your account. Please check the ID."
        else:
            recent = db_recent_fn(user_id) if db_recent_fn and user_id else []
            if recent:
                lines = "\n".join(f"• **{c['complaint_id']}** {c['title']}: {_title(c['status'])}" for c in recent)
                text = f"Here are your latest complaints:\n{lines}\n\nSend me an ID for full details."
            else:
                text = ("To track a complaint, send me its ID (for example CVX-2026-00125), "
                        "or open **My Complaints** in your dashboard.")

    elif intent == "explain_status":
        hits = [k for k in STATUS_EXPLANATIONS if k.replace("_", " ") in low]
        if not hits and "pending" in low:
            hits = ["pending_review", "verification_pending"]
        if hits:
            text = "\n".join(f"**{_title(k)}**: {STATUS_EXPLANATIONS[k]}" for k in hits)
        else:
            text = "Complaint statuses:\n" + "\n".join(
                f"• **{_title(k)}**: {v}" for k, v in STATUS_EXPLANATIONS.items())

    elif intent == "waste_categories":
        hits = [k for k in WASTE_INFO if re.search(rf"(?<!\w){k}(?!\w)", low)]
        if "debris" in low and "construction" not in hits:
            hits.append("construction")
        if "e-waste" in low and "electronic" not in hits:
            hits.append("electronic")
        if hits:
            text = "\n".join(f"**{k.title()} waste**: {WASTE_INFO[k]}" for k in hits)
        else:
            text = "Supported waste categories:\n" + "\n".join(
                f"• **{k.title()}**: {v}" for k, v in WASTE_INFO.items())

    elif intent == "reopen_complaint":
        text = ("If the garbage wasn't cleaned properly:\n"
                "1. Open **My Complaints** and choose the resolved complaint\n"
                "2. Click **Request Reopen**\n"
                "3. Say what is wrong and add a new photo if you can\n\n"
                "Administrators are notified straight away and will send a worker again.")

    elif intent == "resolution_time":
        text = ("Target times depend on severity:\n• **Critical**: 6 hours\n"
                "• **High**: 12 hours\n• **Medium**: 24 hours\n"
                "• **Low**: 48 hours\n\nThese are targets, not guarantees. "
                "Each complaint page shows its own deadline.")
    else:
        text = ("I can help with:\n• **Submitting a complaint**: 'how do I report garbage'\n"
                "• **Tracking**: 'track my complaints' or a complaint ID\n"
                "• **Statuses**: 'what does verification pending mean'\n"
                "• **Waste categories**: 'what is organic waste'\n"
                "• **Reopening**: 'garbage is still not cleaned'\n\nWhat would you like to know?")

    return {"response": text, "intent": intent, "complaint_id_found": complaint_id}
