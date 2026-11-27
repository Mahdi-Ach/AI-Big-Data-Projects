from app.evaluation.metrics import (
    recall_at_k,
    reciprocal_rank,
    mean_reciprocal_rank
)


def main():

    results = [
        {
            "chunk": {
                "page": 2,
                "metadata": {
                    "source": "autre_document.pdf"
                }
            }
        },
        {
            "chunk": {
                "page": 1,
                "metadata": {
                    "source": "tarifs_particuliers_2025.pdf"
                }
            }
        },
        {
            "chunk": {
                "page": 3,
                "metadata": {
                    "source": "autre_document.pdf"
                }
            }
        }
    ]

    recall = recall_at_k(
        results,
        "tarifs_particuliers_2025.pdf",
        1,
        k=5
    )

    mrr = reciprocal_rank(
        results,
        "tarifs_particuliers_2025.pdf",
        1
    )

    average_mrr = mean_reciprocal_rank([1.0, 0.5, 0.0])

    print("Recall@5 :", recall)
    print("MRR :", mrr)
    print("Mean Reciprocal Rank :", average_mrr)


if __name__ == "__main__":
    main()