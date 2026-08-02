import sys
import os

# Add workspace path to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from database.connection import init_db, SessionLocal
from database.seed import seed_initial_faqs
from database.models import FAQ, Ticket
from services.faq_service import FAQService
from services.ai_service import ai_service
from utils.logger import logger

def run_tests():
    logger.info("--- STARTING HELPDESK SYSTEM INTEGRATION TESTS ---")

    # 1. Initialize Database
    init_db()
    db = SessionLocal()
    try:
        # 2. Seed FAQs
        seed_initial_faqs(db)
        faqs = FAQService.get_all_faqs(db)
        logger.info(f"Loaded {len(faqs)} FAQs from SQLite.")

        # 3. Initialize AI Service
        faq_dicts = [f.to_dict() for f in faqs]
        ai_service.initialize(faq_dicts)
        assert ai_service.is_initialized, "AI Service failed to initialize"

        # 4. Test Ticket Classification Requirements
        test_queries = [
            ("I forgot my password.", "Account", "Matched"),
            ("Password is incorrect.", "Account", "Matched"),
            ("How do I check my leave balance?", "Leave", "Matched"),
            ("What is the secret recipe for quantum coffee?", "Unknown", "Escalated")
        ]

        logger.info("\n--- TESTING TICKET CLASSIFICATION ---")
        for query, expected_cat, expected_status in test_queries:
            result = ai_service.classify_ticket(query)
            logger.info(f"Query: '{query}' -> Category: '{result['predicted_category']}' | Status: '{result['status']}' | Score: {result['similarity_score']}")
            
            assert result['status'] == expected_status, f"Expected status {expected_status}, got {result['status']}"
            if expected_status == "Matched":
                assert result['predicted_category'] == expected_cat, f"Expected category {expected_cat}, got {result['predicted_category']}"
                assert result['similarity_score'] >= ai_service.threshold, f"Score {result['similarity_score']} below threshold"
            else:
                assert result['similarity_score'] < ai_service.threshold, "Escalated query should have score < threshold"

        # 5. Test Admin FAQ CRUD & Embedding Rebuild
        logger.info("\n--- TESTING ADMIN FAQ CRUD & VECTOR REBUILD ---")
        from models.schemas import FAQCreate
        new_faq = FAQService.create_faq(db, FAQCreate(
            category="VPN",
            question="How do I connect to corporate VPN?",
            answer="Open Cisco AnyConnect client and click Connect using your 2FA token."
        ))
        logger.info(f"Created new FAQ ID: {new_faq.id}")

        # Test query for newly added FAQ
        vpn_result = ai_service.classify_ticket("How do I connect to corporate VPN?")
        logger.info(f"VPN Query Result: Category: '{vpn_result['predicted_category']}' | Status: '{vpn_result['status']}' | Score: {vpn_result['similarity_score']}")
        assert vpn_result['status'] == "Matched", "Newly added FAQ should be matched after automatic embedding sync"

        # Cleanup test FAQ
        FAQService.delete_faq(db, new_faq.id)
        logger.info(f"Deleted test FAQ ID: {new_faq.id}")

        # 6. Test K-Means Ticket Clustering
        logger.info("\n--- TESTING K-MEANS TICKET CLUSTERING ---")
        sample_queries = [
            "I forgot my password.",
            "Password is incorrect.",
            "Cannot login with my password.",
            "How do I check my leave balance?",
            "Apply for annual vacation leave.",
            "Where is my invoice statement?",
            "Monthly billing statement query."
        ]
        cluster_out = ai_service.cluster_tickets(sample_queries, num_clusters=3)
        logger.info(f"Clustering output ({cluster_out['num_clusters']} clusters): {cluster_out['clusters']}")
        assert len(cluster_out['clusters']) == 3, "Expected 3 clusters"

        logger.info("\n✅ ALL INTEGRATION TESTS PASSED SUCCESSFULLY!")

    finally:
        db.close()

if __name__ == "__main__":
    run_tests()
