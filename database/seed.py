from sqlalchemy.orm import Session
from database.models import FAQ, Ticket
from utils.logger import logger

INITIAL_FAQS = [
    {
        "category": "Account",
        "question": "I forgot my password.",
        "answer": "Click 'Forgot Password' on the login screen and follow the instructions sent to your registered email address."
    },
    {
        "category": "Account",
        "question": "Password is incorrect.",
        "answer": "Verify your credentials. If the issue persists, reset your password using the 'Forgot Password' link."
    },
    {
        "category": "Account",
        "question": "How do I update my profile picture or email address?",
        "answer": "Go to User Settings -> Profile -> Edit Details to update your personal information and profile avatar."
    },
    {
        "category": "Leave",
        "question": "How do I check my leave balance?",
        "answer": "Open Employee Portal → Leave → Leave Balance to view accrued, taken, and remaining paid leave."
    },
    {
        "category": "Leave",
        "question": "How do I apply for annual leave or sick leave?",
        "answer": "Navigate to Employee Portal → Leave Requests → Apply New, select leave type and date range, then submit for manager approval."
    },
    {
        "category": "IT Support",
        "question": "How do I request a new software license?",
        "answer": "Submit an IT Access Request form on the Internal Service Desk with supervisor sign-off."
    },
    {
        "category": "IT Support",
        "question": "My VPN connection keeps dropping.",
        "answer": "Ensure your security credentials are updated, restart the VPN client, or try reconnecting via the secondary server gateway."
    },
    {
        "category": "Billing",
        "question": "Where can I view my monthly invoice?",
        "answer": "Navigate to Billing → Invoices in your company dashboard to view and download monthly PDF billing statements."
    },
    {
        "category": "Billing",
        "question": "How do I update our team's payment method or credit card?",
        "answer": "Go to Billing → Payment Settings and click 'Update Payment Method' to enter your new card details."
    }
]

def seed_initial_faqs(db: Session):
    existing_count = db.query(FAQ).count()
    if existing_count == 0:
        logger.info("Seeding initial FAQ records into SQLite database...")
        for item in INITIAL_FAQS:
            faq = FAQ(
                category=item["category"],
                question=item["question"],
                answer=item["answer"]
            )
            db.add(faq)
        db.commit()
        logger.info(f"Successfully seeded {len(INITIAL_FAQS)} initial FAQs.")
    else:
        logger.info(f"Database already contains {existing_count} FAQs. Skipping seed.")
