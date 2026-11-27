
from pwdlib import PasswordHash


password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """
    Génère un hash sécurisé du mot de passe.
    """
    return password_hash.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """
    Vérifie si le mot de passe correspond au hash.
    """
    return password_hash.verify(
        plain_password,
        hashed_password
    )
