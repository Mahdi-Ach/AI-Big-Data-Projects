from app.evaluation.dataset import load_evaluation_dataset


def main():

    dataset = load_evaluation_dataset(
        "data/evaluation/questions.json"
    )

    print("===== EVALUATION DATASET =====")
    print(f"Nombre de questions : {len(dataset)}")

    for item in dataset:
        print(
            f"ID : {item['id']} | "
            f"Question : {item['question']} | "
            f"Réponse attendue : {item['should_answer']}"
        )


if __name__ == "__main__":
    main()