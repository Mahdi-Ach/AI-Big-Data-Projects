
import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"


def generate_answer(question: str) -> str:
    """
    Send a question to the local Ollama model and return its answer.
    """

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {
                "role": "user",
                "content": question
            }
        ],
        "stream": False,
        "options": {
            "temperature": 0.1,
            "num_predict": 700
        }
    }

    request = Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))

        return result["message"]["content"]

    except HTTPError as error:
        raise RuntimeError(
            f"Ollama API error: HTTP {error.code}"
        ) from error

    except URLError as error:
        raise RuntimeError(
            "Impossible de contacter Ollama. Vérifie qu'Ollama est démarré."
        ) from error

    except (KeyError, json.JSONDecodeError) as error:
        raise RuntimeError(
            "Réponse Ollama invalide."
        ) from error
