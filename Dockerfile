# Étape 1 : Image de base
FROM python:3.11-slim

# Étape 2 : Définir le répertoire de travail
WORKDIR /app

# Étape 3 : Copier les fichiers de l’application
COPY . /app

# Étape 4 : Installer les dépendances
RUN pip install --no-cache-dir -r requirements.txt

# Étape 5 : Définir les variables d’environnement pour Flask
ENV FLASK_APP=inf349:create_app
ENV FLASK_RUN_HOST=0.0.0.0
ENV FLASK_ENV=production

# Étape 6 : Exposer le port
EXPOSE 5000

# Étape 7 : Commande de lancement — init DB puis run
CMD flask init-db && flask run --port=5000