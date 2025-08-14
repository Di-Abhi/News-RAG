import chromadb, hashlib
from chromadb.utils import embedding_functions
from rank_bm25 import BM25Okapi

class HybridIndex:
    def __init__(self, persist_dir="chroma_store", model_name="all-MiniLM-L6-v2"):
        self.chroma_client = chromadb.PersistentClient(path=persist_dir)
        self.coll = self.chroma_client.get_or_create_collection(
            name="news",
            metadata={"hnsw:space": "cosine"},
            embedding_function=embedding_functions.SentenceTransformerEmbeddingFunction(model_name=model_name)
        )
        self.bm25 = None
        self.docs = []  # raw texts
        self.meta = []  # metadata dicts

    def add_batch(self, records):
        docs, ids, metadatas = [], [], []
        for r in records:
            uid = hashlib.md5(r["url"].encode()).hexdigest()
            docs.append(r["text"])
            ids.append(uid)
            metadatas.append({k: r[k] for k in r if k != "text"})
            self.docs.append(r["text"])
            self.meta.append(metadatas[-1])
        if docs:
            self.coll.add(documents=docs, ids=ids, metadatas=metadatas)
            tokenized = [d.split() for d in self.docs]
            self.bm25 = BM25Okapi(tokenized)

    def hybrid_search(self, query, k=8, alpha=0.35, beta=0.45, gamma=0.15, delta=0.05):
        if not self.docs:
            return []
        # BM25 scores (approximate alignment by using the first score as baseline)
        bm_scores = self.bm25.get_scores(query.split()) if self.bm25 else [0.0] * len(self.docs)

        # Vector search
        res = self.coll.query(query_texts=[query], n_results=min(k*3, 30))
        vec_docs = res["documents"][0]
        vec_meta = res["metadatas"][0]
        vec_ids  = res["ids"][0]
        vec_scores = res["distances"][0]  # smaller is closer for cosine in Chroma

        import numpy as np
        vec_sims = 1 - np.array(vec_scores)  # convert distance to similarity

        candidates = []
        for i, (d, m, _id, vs) in enumerate(zip(vec_docs, vec_meta, vec_ids, vec_sims)):
            source_prior = float(m.get("source_prior", 0.6))
            recency_boost = float(m.get("recency_boost", 0.7))
            # Find the corresponding BM25 score for this document
            doc_index = None
            for j, doc_text in enumerate(self.docs):
                if doc_text == d:
                    doc_index = j
                    break
            bm = float(bm_scores[doc_index]) if doc_index is not None and doc_index < len(bm_scores) else 0.0
            score = alpha*bm + beta*vs + gamma*recency_boost + delta*source_prior
            candidates.append((score, d, m, _id))
        candidates.sort(reverse=True, key=lambda x: x[0])
        return candidates[:k]
