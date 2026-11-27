def reciprocal_rank_fusion(
    vector_results: list[dict],
    keyword_results: list[dict],
    top_k: int = 5,
    rrf_k: int = 60
) -> list[dict]:

    fused_results = {}

    rankings = [
        ("vector_rank", vector_results),
        ("keyword_rank", keyword_results)
    ]

    for rank_name, results in rankings:
        for rank, result in enumerate(results, start=1):

            chunk_id = result["chunk_id"]

            if chunk_id not in fused_results:
                fused_results[chunk_id] = {
                    "chunk": result,
                    "rrf_score": 0.0,
                    "vector_rank": None,
                    "keyword_rank": None
                }

            fused_results[chunk_id]["rrf_score"] += (
                1 / (rrf_k + rank)
            )

            fused_results[chunk_id][rank_name] = rank

    ranked_results = sorted(
        fused_results.values(),
        key=lambda item: item["rrf_score"],
        reverse=True
    )

    return ranked_results[:top_k]