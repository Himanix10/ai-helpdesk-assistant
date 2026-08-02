import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from backend.config import settings
from utils.logger import logger
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Try loading SentenceTransformers & FAISS
SENTENCE_TRANSFORMERS_AVAILABLE = False
FAISS_AVAILABLE = False

if not settings.USE_TFIDF_ENGINE:
    try:
        from sentence_transformers import SentenceTransformer
        SENTENCE_TRANSFORMERS_AVAILABLE = True
    except Exception as e:
        logger.warning(f"SentenceTransformers unavailable ({e}). Utilizing Scikit-Learn TF-IDF Cosine Vector Engine.")

    try:
        import faiss
        FAISS_AVAILABLE = True
    except Exception as e:
        FAISS_AVAILABLE = False
else:
    logger.info("Memory optimization enabled (USE_TFIDF_ENGINE=true). Utilizing lightweight TF-IDF Cosine Vector Engine (<80MB RAM).")

class AIService:
    """
    AI Service for Helpdesk Support:
    1. Dense Engine: SentenceTransformer ('all-MiniLM-L6-v2') embeddings + FAISS / Cosine Similarity.
    2. Lightweight Engine: Scikit-Learn TF-IDF N-gram Cosine Vector Engine (<80MB RAM for cloud 512MB free tiers).
    3. Ticket Clustering: K-Means clustering for issue trend discovery.
    """
    def __init__(self, model_name: str = settings.MODEL_NAME, threshold: float = settings.SIMILARITY_THRESHOLD):
        self.model_name = model_name
        self.threshold = threshold
        self.st_model = None
        self.tfidf_vectorizer = None
        self.faqs_data: List[Dict[str, Any]] = []
        self.embeddings: Optional[np.ndarray] = None
        self.faiss_index = None
        self.engine_type = "TF-IDF N-Gram Engine"
        self.is_initialized = False

    def initialize(self, faqs: List[Dict[str, Any]]):
        """
        Loads the embedding model and indexes the FAQ database.
        """
        global SENTENCE_TRANSFORMERS_AVAILABLE
        if SENTENCE_TRANSFORMERS_AVAILABLE and not settings.USE_TFIDF_ENGINE:
            try:
                logger.info(f"Attempting to load SentenceTransformer model: {self.model_name}...")
                self.st_model = SentenceTransformer(self.model_name)
                self.engine_type = "SentenceTransformers (all-MiniLM-L6-v2)"
                logger.info("SentenceTransformer loaded successfully.")
            except Exception as e:
                logger.warning(f"Failed to load SentenceTransformer model ({e}). Switching to TF-IDF Engine.")
                self.st_model = None
                self.engine_type = "TF-IDF N-Gram Engine"
        else:
            self.st_model = None
            self.engine_type = "TF-IDF N-Gram Engine"

        self.rebuild_faq_index(faqs)
        self.is_initialized = True

    def rebuild_faq_index(self, faqs: List[Dict[str, Any]]):
        """
        Generates vectors for all active FAQs and updates the in-memory index.
        """
        self.faqs_data = faqs
        if not faqs:
            self.embeddings = None
            self.faiss_index = None
            logger.info("FAQ database is empty. Vector index cleared.")
            return

        questions = [faq["question"] for faq in faqs]
        logger.info(f"Indexing {len(questions)} FAQs using {self.engine_type}...")

        if self.st_model is not None:
            # Dense 384d vector encoding with unit normalization
            embeddings = self.st_model.encode(questions, convert_to_numpy=True, normalize_embeddings=True)
            self.embeddings = embeddings.astype('float32')

            if FAISS_AVAILABLE:
                try:
                    dim = self.embeddings.shape[1]
                    index = faiss.IndexFlatIP(dim)
                    index.add(self.embeddings)
                    self.faiss_index = index
                    logger.info(f"FAISS vector index built with {index.ntotal} vectors.")
                except Exception as e:
                    logger.warning(f"FAISS setup error ({e}), using NumPy cosine matrix.")
                    self.faiss_index = None
        else:
            # Lightweight TF-IDF vectorizer (word n-grams)
            self.tfidf_vectorizer = TfidfVectorizer(
                ngram_range=(1, 3),
                sublinear_tf=True,
                analyzer='word'
            )
            self.embeddings = self.tfidf_vectorizer.fit_transform(questions).toarray()
            self.faiss_index = None
            logger.info("TF-IDF vector matrix generated successfully.")

    def compute_similarity(self, query: str) -> Tuple[Optional[Dict[str, Any]], float]:
        """
        Computes cosine similarity between user ticket query and indexed FAQ embeddings.
        Returns: (best_matching_faq_dict, similarity_score)
        """
        if not self.faqs_data or self.embeddings is None:
            return None, 0.0

        if self.st_model is not None:
            query_vec = self.st_model.encode([query], convert_to_numpy=True, normalize_embeddings=True).astype('float32')

            if FAISS_AVAILABLE and self.faiss_index is not None:
                scores, indices = self.faiss_index.search(query_vec, 1)
                best_idx = indices[0][0]
                best_score = float(scores[0][0])
                if best_idx != -1 and best_idx < len(self.faqs_data):
                    return self.faqs_data[best_idx], best_score
            else:
                scores = np.dot(query_vec, self.embeddings.T)[0]
                best_idx = int(np.argmax(scores))
                best_score = float(scores[best_idx])
                return self.faqs_data[best_idx], best_score
        else:
            if self.tfidf_vectorizer is None:
                return None, 0.0

            query_vec = self.tfidf_vectorizer.transform([query]).toarray()
            scores = cosine_similarity(query_vec, self.embeddings)[0]
            best_idx = int(np.argmax(scores))
            best_score = float(scores[best_idx])
            return self.faqs_data[best_idx], best_score

        return None, 0.0

    def classify_ticket(self, user_query: str) -> Dict[str, Any]:
        """
        Classifies support ticket against knowledge base FAQs using cosine similarity threshold.
        """
        clean_query = user_query.strip()
        if not clean_query:
            raise ValueError("Ticket query text cannot be empty.")

        matched_faq, score = self.compute_similarity(clean_query)

        # Dynamic threshold matching
        effective_threshold = self.threshold if self.st_model is not None else 0.45

        if matched_faq and score >= effective_threshold:
            return {
                "user_query": clean_query,
                "predicted_category": matched_faq["category"],
                "similarity_score": round(score, 4),
                "status": "Matched",
                "threshold": self.threshold,
                "engine_used": self.engine_type,
                "matched_faq": {
                    "id": matched_faq["id"],
                    "question": matched_faq["question"],
                    "answer": matched_faq["answer"],
                    "category": matched_faq["category"]
                },
                "recommendation": f"Matched FAQ with {round(score*100, 1)}% confidence using {self.engine_type}."
            }
        else:
            fallback_category = matched_faq["category"] if matched_faq else "General Support"
            return {
                "user_query": clean_query,
                "predicted_category": "Unknown",
                "similarity_score": round(score, 4) if matched_faq else 0.0,
                "status": "Escalated",
                "threshold": self.threshold,
                "engine_used": self.engine_type,
                "matched_faq": None,
                "recommendation": (
                    f"No FAQ matched the required similarity threshold ({int(self.threshold * 100)}%). "
                    f"Nearest topic was '{fallback_category}' ({round(score*100, 1)}% match). "
                    "Recommend escalating ticket to human support agent."
                )
            }

    def cluster_tickets(self, ticket_queries: List[str], num_clusters: int = 3) -> Dict[str, Any]:
        """
        Clusters historical support tickets using K-Means.
        """
        if not ticket_queries:
            return {"num_clusters": 0, "clusters": []}

        actual_k = min(num_clusters, len(ticket_queries))
        if actual_k < 1:
            actual_k = 1

        if self.st_model is not None:
            vecs = self.st_model.encode(ticket_queries, convert_to_numpy=True, normalize_embeddings=True)
        else:
            vec_model = TfidfVectorizer(ngram_range=(1, 2))
            vecs = vec_model.fit_transform(ticket_queries).toarray()

        kmeans = KMeans(n_clusters=actual_k, random_state=42, n_init=10)
        labels = kmeans.fit_predict(vecs)

        clusters_result = []
        for cluster_id in range(actual_k):
            cluster_indices = np.where(labels == cluster_id)[0]
            cluster_queries = [ticket_queries[i] for i in cluster_indices]

            words = []
            for q in cluster_queries:
                words.extend([w.lower().strip("?,.!") for w in q.split() if len(w) > 3])

            from collections import Counter
            common_words = [word for word, _ in Counter(words).most_common(5)]

            clusters_result.append({
                "cluster_id": cluster_id + 1,
                "theme_keywords": common_words if common_words else ["support", "query"],
                "ticket_count": len(cluster_queries),
                "sample_queries": cluster_queries[:3]
            })

        return {
            "num_clusters": actual_k,
            "clusters": clusters_result
        }

ai_service = AIService()
