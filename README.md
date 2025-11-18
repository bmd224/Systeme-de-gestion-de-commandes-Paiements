# Systeme de gestion de commandes&Paiements
Gestion de paiements, traitement en tâche de fond avec RQ, et une interface utilisateur HTML complète.
- Python 3.11
- Flask (serveur web)
- Peewee (ORM SQL)
- PostgreSQL (base de données relationnelle)
- Redis (cache)
- RQ (Redis Queue – tâches asynchrones)
- HTML / CSS / JavaScript (frontend)
- Docker & Docker Compose (déploiement local)
##  Fonctionnalités clés
-  Création d’une commande avec **un ou plusieurs produits**
-  Validation des champs obligatoires (produits, email, livraison, carte)
-  Paiement simulé via API externe (serveur du prof)
-  Paiement en **tâche de fond via RQ**
-  Affichage / suivi d’une commande (via Redis si payée)
-  Mise à jour de commande (infos client ou carte)
-  Interface HTML (formulaire interactif pour chaque étape)
-  Déploiement via Docker Compose
##  Routes importantes
- `POST /order` -> Création d’une commande
- `GET /order/<id>` -> Consultation
- `PUT /order/<id>` -> Mise à jour ou Paiement
Pages utilisateur:
- `/accueil` -> Menu principal
- `/products` -> Liste produits
- `/order/new` -> Formulaire de commande
- `/suivi` -> Suivre une commande
- `/update` -> Mettre à jour ou payer
## Docker & Ports
**port `5001`**.
### Lancer le projet :
```bash
docker compose up --build
```
### Initialiser la base de données :
```bash
docker compose exec web flask --app inf349 init-db
```
## `requirements.txt`
Dépendances:
Flask
peewee
redis
rq
requests
## Commandes utiles
### Lancer le serveur en local:
```bash
FLASK_DEBUG=True FLASK_APP=inf349 REDIS_URL=redis://localhost DB_HOST=localhost DB_USER=user DB_PASSWORD=pass DB_PORT=5432 DB_NAME=api8inf349 flask run --port=5001
### Lancer un worker :
```bash
python worker.py
Ou via Docker :
```bash
docker compose up worker
```
