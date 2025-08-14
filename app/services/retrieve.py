def retrieve(index, query, k=8):
    return index.hybrid_search(query, k=k)
