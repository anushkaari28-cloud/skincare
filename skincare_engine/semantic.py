from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.cluster import KMeans

def similarity_search(query: str, documents: list[str], top_k: int = 5) -> list[tuple[int, float]]:
    if not documents or not query.strip():
        return []
    matrix = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform([query] + documents)
    scores = cosine_similarity(matrix[0:1], matrix[1:]).ravel()
    return sorted(enumerate(scores), key=lambda item: item[1], reverse=True)[:top_k]

def cluster_texts(documents: list[str], n_clusters: int = 4) -> list[int]:
    if not documents:
        return []
    if len(documents) == 1:
        return [0]
    n = min(max(2, n_clusters), len(documents))
    matrix = TfidfVectorizer(stop_words="english", max_features=3000).fit_transform(documents)
    return KMeans(n_clusters=n, random_state=42, n_init=10).fit_predict(matrix).tolist()
