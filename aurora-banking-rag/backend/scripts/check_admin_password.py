from getpass import getpass

from sqlalchemy import select

from app.core.security import verify_password
from app.db.session import SessionLocal
from app.models.user import User

db = SessionLocal()

try:
    email = input("Email admin: ").strip().lower()
    password = getpass("Mot de passe: ")

    user = db.scalar(select(User).where(User.email == email))

    if user is None:
        print("RESULTAT: utilisateur introuvable")
    elif not user.password_hash:
        print("RESULTAT: aucun hash de mot de passe")
    elif verify_password(password, user.password_hash):
        print("RESULTAT: mot de passe valide")
    else:
        print("RESULTAT: mot de passe incorrect")
finally:
    db.close()
