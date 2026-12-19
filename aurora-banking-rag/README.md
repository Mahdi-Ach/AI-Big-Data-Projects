# Aurora Banking RAG

Assistant bancaire intelligent basé sur le **Retrieval-Augmented Generation (RAG)**. Le projet permet d'interroger des documents bancaires PDF en langage naturel, avec des réponses contextualisées et des références aux sources documentaires.

## Fonctionnalités

### Assistant bancaire
- Questions en langage naturel sur les documents bancaires.
- Recherche hybride combinant recherche vectorielle et recherche lexicale.
- Classement des résultats avec un reranker.
- Génération des réponses avec Ollama.
- Références aux documents sources pour faciliter la vérification des réponses.

### Administration
- Authentification avec gestion des rôles.
- Tableau de bord avec statistiques documentaires.
- Import de documents PDF.
- Extraction et indexation des contenus.
- Gestion des documents et de leurs versions.
- Isolation des données par banque.

### Traitement documentaire
- Extraction de contenu PDF.
- Prise en charge des structures textuelles et des tableaux.
- Découpage en chunks.
- Génération d'embeddings multilingues.
- Stockage des vecteurs avec PostgreSQL et pgvector.

## Architecture technique

| Composant | Technologie |
|---|---|
| Backend | Python, FastAPI |
| Frontend | Next.js 16, React 19, TypeScript |
| Base de données | PostgreSQL 17 |
| Recherche vectorielle | pgvector |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Embeddings | multilingual-e5-small |
| Reranking | Cross-Encoder |
| LLM | Ollama – Qwen 2.5 3B |
| Extraction PDF | PyMuPDF |
| Authentification | JWT, cookies HttpOnly, Argon2 |

## Prérequis

Installer les outils suivants :

- Python 3.12
- Node.js et npm
- Docker Desktop avec Docker Compose
- Ollama

## Installation

### 1. Cloner le projet

```bash
git clone https://github.com/Mahdi-Ach/AI-Big-Data-Projects.git
cd AI-Big-Data-Projects/aurora-banking-rag
```

### 2. Configurer PostgreSQL

Le projet utilise PostgreSQL 17 avec pgvector.

À la racine du projet, créer un fichier `.env` pour Docker Compose :

```env
POSTGRES_DB=aurora_banking
POSTGRES_USER=postgres
POSTGRES_PASSWORD=change_this_password
POSTGRES_PORT=5436
```

Démarrer la base de données :

```bash
docker compose up -d db
```

Vérifier son état :

```bash
docker compose ps
```

### 3. Configurer le backend

Se placer dans le dossier backend :

```bash
cd backend
```

Créer un environnement virtuel :

```powershell
py -3.12 -m venv .venv
```

L'activer sous Windows PowerShell :

```powershell
.\.venv\Scripts\Activate.ps1
```

Installer les dépendances :

```bash
python -m pip install --upgrade pip
pip install -e ".[dev]"
```

Créer le fichier `.env` dans `backend/`, à partir de `.env.example`.

Configurer notamment :

```env
APP_NAME=Aurora Banking RAG
APP_VERSION=0.1.0
ENVIRONMENT=development
DEBUG=false

DATABASE_URL=postgresql+psycopg://postgres:change_this_password@localhost:5436/aurora_banking

JWT_SECRET_KEY=replace_with_a_secure_random_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=qwen2.5:3b
OLLAMA_TIMEOUT=120
OLLAMA_TEMPERATURE=0.1

EMBEDDING_MODEL=intfloat/multilingual-e5-small
EMBEDDING_DIMENSION=384

CHUNK_SIZE=500
CHUNK_OVERLAP=100
```

**Important :** les identifiants PostgreSQL doivent correspondre à ceux du fichier `.env` utilisé par Docker Compose.

Générer une clé JWT aléatoire et suffisamment longue avant toute utilisation réelle.

### 4. Initialiser la base de données
Depuis le dossier backend, avec l'environnement virtuel activé :
```bash
alembic upgrade head
```
Cette commande applique les migrations disponibles et crée les tables nécessaires dans PostgreSQL.

Créer les données initiales

Une fois les migrations terminées, exécuter :
```bash
python -m scripts.seed_database
```
Ce script initialise les données indispensables au fonctionnement de l'application, notamment la banque Banque Aurore, identifiée par le code AURORE.

Le script est idempotent : s'il est exécuté plusieurs fois, il ne crée pas de doublons.

Important : cette étape est nécessaire lors de la première initialisation d'une nouvelle base de données.

Après l'initialisation de la base de données, créer le compte administrateur :

```powershell
python -m scripts.create_admin
```

Suivre les instructions pour renseigner l'adresse e-mail et le mot de passe du compte administrateur.

Ce compte permet de se connecter à l'interface de l'application et d'accéder aux fonctionnalités réservées aux administrateurs.

### 5. Configurer Ollama

Démarrer Ollama, puis télécharger le modèle utilisé par défaut :

```bash
ollama pull qwen2.5:3b
```

Vérifier que le modèle est disponible :

```bash
ollama list
```

Ollama doit être accessible à l'adresse :

```text
http://localhost:11434
```

Le modèle d'embeddings `intfloat/multilingual-e5-small` est chargé par la bibliothèque Sentence Transformers. Le premier lancement peut nécessiter un téléchargement depuis Hugging Face.

## Création du compte administrateur

**Cette étape est indispensable pour accéder aux fonctionnalités d'administration.**

Le projet fournit un script dédié :

```text
backend/scripts/create_admin.py
```

Il n'existe pas de compte administrateur avec des identifiants prédéfinis.

Depuis le dossier `backend`, avec l'environnement virtuel activé, exécuter :

```bash
python -m scripts.create_admin
```

Le programme demande successivement :

```text
Admin email:
Full name:
Password (minimum 12 characters):
Confirm password:
```

Renseigner les informations souhaitées.

Le mot de passe doit :
- Contenir au moins 12 caractères.
- Être identique lors de la confirmation.

Le script :
1. Recherche la banque `AURORE`.
2. Vérifie que l'adresse e-mail n'est pas déjà utilisée.
3. Hache le mot de passe avec Argon2.
4. Crée le compte avec le rôle `ADMIN`.
5. Associe le compte à la banque `AURORE`.

Un message de confirmation indique que le compte administrateur a été créé.

**En cas d'erreur `Bank AURORE not found` :** la banque doit être créée dans la base avant de pouvoir créer le compte administrateur.

## Démarrage du backend

Depuis le dossier `backend` :

```bash
uvicorn app.main:app --reload
```

L'API est accessible à l'adresse :

```text
http://localhost:8000
```

Documentation interactive :

```text
http://localhost:8000/docs
```

Vérification de santé :

```text
http://localhost:8000/health
```

## Démarrage du frontend

Ouvrir un deuxième terminal et se placer dans le dossier frontend :

```bash
cd frontend
```

Installer les dépendances :

```bash
npm ci
```

Démarrer le serveur de développement :

```bash
npm run dev
```

Ouvrir l'application :

```text
http://localhost:3000
```

Se connecter avec l'adresse e-mail et le mot de passe du compte administrateur créé précédemment.

## API

Les principales routes exposées sont les suivantes :

### Authentification

| Méthode | Route | Description |
|---|---|---|
| POST | `/api/v1/auth/login` | Connexion |
| GET | `/api/v1/auth/me` | Informations utilisateur connecté |
| POST | `/api/v1/auth/logout` | Déconnexion |

L'authentification utilise un cookie `access_token` HttpOnly.

### Chat

| Méthode | Route | Description |
|---|---|---|
| POST | `/api/v1/chat` | Poser une question bancaire |

La route nécessite un utilisateur authentifié.

### Administration

| Méthode | Route | Description |
|---|---|---|
| GET | `/api/v1/admin/stats` | Statistiques documentaires |
| GET | `/api/v1/admin/documents` | Liste des documents |
| POST | `/api/v1/admin/documents/upload` | Import et indexation d'un PDF |
| DELETE | `/api/v1/admin/documents/{document_id}` | Suppression d'un document |

Les routes d'administration nécessitent un utilisateur possédant le rôle `ADMIN`.

L'import PDF accepte notamment les informations suivantes :
- Fichier PDF (20 Mo maximum).
- Titre.
- Catégorie.
- Date de début de validité.
- Langue.
- Date de fin de validité facultative.
- Description facultative.

## Structure du projet

```text
aurora-banking-rag/
│
├── backend/
│   ├── alembic/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── ingestion/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── scripts/
│   │   ├── create_admin.py
│   │   ├── benchmark_reranker.py
│   │   ├── evaluate_generation.py
│   │   └── reindex_embeddings.py
│   ├── tests/
│   ├── pyproject.toml
│   └── alembic.ini
│
├── frontend/
│   ├── app/
│   ├── public/
│   ├── package.json
│   └── next.config.ts
│
├── data/
├── docs/
├── storage/
├── docker-compose.yml
└── README.md
```

## Tests et qualité du code

Depuis le dossier `backend` :

Exécuter les tests :

```bash
pytest
```

Vérifier le style du code :

```bash
ruff check .
```

Vérifier les types :

```bash
mypy app
```

## Sécurité

Quelques précautions importantes :

- Ne jamais publier les fichiers `.env` et `.env.local`.
- Utiliser une clé JWT aléatoire et confidentielle.
- Utiliser des mots de passe robustes.
- Ne pas réutiliser les configurations de développement en production.
- Activer le mode `Secure` des cookies lorsque l'application est déployée en HTTPS.
- Configurer correctement les origines CORS avant le déploiement.

La configuration actuelle du cookie d'authentification utilise `secure=False` : elle est adaptée au développement local, mais doit être revue pour un déploiement HTTPS.

## Limites

Ce projet constitue un prototype avancé de RAG bancaire. Les résultats générés dépendent de la qualité des documents, de l'extraction, de la recherche et du modèle de langage.

Les réponses doivent être vérifiées à partir des sources documentaires. Le système ne remplace pas les documents contractuels ni les conseils d'un professionnel bancaire.

## Auteur

**Mahdi Achbab**

Projet réalisé dans le cadre de travaux en Intelligence Artificielle et Big Data.
