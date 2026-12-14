# Smart Environment IoT Project

## 1. Introduction

Ce projet consiste à réaliser un système IoT pour surveiller les conditions environnementales de plusieurs salles.

Le système utilise des capteurs simulés qui envoient des informations comme la température, l'humidité, le CO2 et l'occupation.

Les données sont envoyées avec MQTT vers une Gateway Python, puis traitées par Node-RED et enregistrées dans une base de données PostgreSQL.

Un Dashboard permet de visualiser les mesures et de contrôler la ventilation simulée de chaque salle.

## 2. Architecture du projet

Le projet contient les éléments suivants :

- **Simulators :** trois programmes Python qui simulent les capteurs de trois salles.
- **Mosquitto :** utilisé comme Broker MQTT pour la communication entre les composants.
- **Gateway :** reçoit les mesures, vérifie les données et détecte les valeurs anormales.
- **Node-RED :** reçoit les données et gère leur traitement.
- **PostgreSQL :** stocke les mesures et les alertes.
- **Dashboard :** affiche les informations et permet de commander la ventilation.

### Fonctionnement général

```text
Simulators (Room A, B, C)
          |
          | MQTT
          v
      Mosquitto
          |
          v
    Python Gateway
          |
          | MQTT
          v
      Mosquitto
          |
          v
       Node-RED
        /     \
       v       v
 PostgreSQL  Dashboard
                 |
                 | Commande MQTT
                 v
             Simulators
                 |
                 v
             Ventilation
```

## 3. Technologies utilisées

| Technologie        | Utilisation                                |
| ------------------ | ------------------------------------------ |
| Python             | Simulation des salles et Gateway           |
| Paho MQTT          | Communication MQTT avec Python             |
| Mosquitto          | Broker MQTT                                |
| Node-RED           | Traitement des données                     |
| FlowFuse Dashboard | Affichage des mesures                      |
| PostgreSQL         | Base de données                            |
| Docker             | Exécution des services dans des conteneurs |
| Docker Compose     | Gestion des différents services            |

## 4. Fonctionnalités réalisées

- Simulation de trois salles.
- Génération des mesures de température, humidité, CO2 et occupation.
- Envoi des données avec le protocole MQTT.
- Vérification et traitement des mesures dans la Gateway.
- Détection des seuils et création des alertes.
- Enregistrement des mesures et des alertes dans PostgreSQL.
- Affichage des informations dans le Dashboard.
- Commande de la ventilation depuis le Dashboard.
- Conservation des données après le redémarrage des conteneurs.
- Authentification pour les connexions MQTT et l'accès à l'éditeur Node-RED.

## 5. Organisation des fichiers

```text
smart-environment/
│
├── gateway/
│   └── gateway.py
│
├── simulators/
│   └── room_simulator.py
│
├── mosquitto/
│   └── config/
│       └── mosquitto.conf
│
├── nodered/
│   ├── config/
│   │   └── settings.js
│   ├── flows.json
│   ├── package.json
│   └── package-lock.json
│
├── postgres/
│   └── init.sql
│
├── scripts/
│   ├── prepare_nodered.sh
│   └── test_mqtt.py
│
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

## 6. Installation

### Prérequis

Pour exécuter le projet, il faut avoir installé :

- Git
- Docker
- Docker Compose

### 6.1. Télécharger le projet

```bash
git clone https://github.com/Bilal-47-ng/smart-environment-iot.git

cd smart-environment-iot
```

### 6.2. Configurer les variables d'environnement

Créer le fichier `.env` à partir du fichier d'exemple :

```bash
cp .env.example .env
```

Ouvrir `.env` et remplacer les valeurs `change_me` par des mots de passe personnels.

Les variables concernent :

- La connexion à PostgreSQL.
- La connexion MQTT.
- Le compte administrateur Node-RED.
- La clé secrète de Node-RED.

Pour obtenir le hash du mot de passe Node-RED, exécuter :

```bash
docker run --rm -it \
  --entrypoint node-red \
  nodered/node-red:latest \
  admin hash-pw
```

Copier le hash obtenu dans `NODE_RED_ADMIN_PASSWORD_HASH`.

Pour générer une clé secrète Node-RED :

```bash
openssl rand -hex 32
```

Copier le résultat dans `NODE_RED_CREDENTIAL_SECRET`.

Ne pas partager le fichier `.env` et ne pas l'ajouter à Git.

### 6.3. Configurer Mosquitto

Mosquitto utilise un fichier `passwordfile` pour vérifier les identifiants MQTT.

Créer ce fichier avec la commande suivante :

```bash
docker run --rm -it \
  --user 0:1883 \
  -v "$PWD/mosquitto/config:/mosquitto/config" \
  --entrypoint mosquitto_passwd \
  eclipse-mosquitto:2 \
  -c /mosquitto/config/passwordfile mqtt_user
```

Saisir le même mot de passe que celui défini dans `MQTT_PASSWORD` dans `.env`.

Le fichier `passwordfile` ne doit pas être envoyé sur GitHub.

### 6.4. Préparer Node-RED

Exécuter le script suivant :

```bash
chmod +x scripts/prepare_nodered.sh

./scripts/prepare_nodered.sh
```

Ce script crée le dossier de données Node-RED et copie les fichiers des flows et des dépendances.

### 6.5. Lancer le projet

Construire l'image Python et démarrer les services :

```bash
docker compose up -d --build
```

Installer les dépendances Node-RED :

```bash
docker compose exec -w /data nodered npm install --omit=dev
```

Redémarrer Node-RED :

```bash
docker compose restart nodered
```

Vérifier que les conteneurs fonctionnent :

```bash
docker compose ps
```

## 7. Configuration de Node-RED

Lors de la première installation, ouvrir l'éditeur Node-RED.

Il faut configurer les identifiants des connexions :

- **MQTT :** utiliser `MQTT_USERNAME` et `MQTT_PASSWORD` du fichier `.env`.
- **PostgreSQL :** utiliser `POSTGRES_DB`, `POSTGRES_USER` et `POSTGRES_PASSWORD`.

Après la configuration, déployer les flows depuis l'éditeur.

## 8. Accès au Dashboard

Après le démarrage des services, les adresses sont :

| Service         | Adresse                                                            |
| --------------- | ------------------------------------------------------------------ |
| Node-RED Editor | [http://localhost:1881](http://localhost:1881)                     |
| Dashboard       | [http://localhost:1881/dashboard](http://localhost:1881/dashboard) |
| MQTT Broker     | localhost:1884                                                     |

L'accès à l'éditeur Node-RED nécessite le compte administrateur configuré dans `.env`.

## 9. Vérification et tests

Pour vérifier les services :

```bash
docker compose ps
```

Pour consulter les logs de la Gateway :

```bash
docker compose logs -f gateway
```

Pour consulter les logs d'un simulateur :

```bash
docker compose logs -f simulator_room_a
```

Pour tester la communication MQTT depuis la machine :

Créer un environnement virtuel Python :

```bash
python3 -m venv .venv

source .venv/bin/activate
```

Installer les dépendances :

```bash
pip install -r requirements.txt
```

Lancer le test :

```bash
python scripts/test_mqtt.py
```

## 10. Stockage des données

Les données sont conservées dans les dossiers suivants :

- `postgres/data/` : données PostgreSQL.
- `mosquitto/data/` : données persistantes MQTT.
- `mosquitto/log/` : fichiers de logs Mosquitto.
- `nodered/data/` : données et configuration Node-RED.

Ces dossiers ne sont pas envoyés sur GitHub.

**Attention :** ne pas utiliser `docker compose down -v` pour arrêter le projet si l'on souhaite conserver les données.

## 11. Sécurité

Quelques mesures de sécurité ont été ajoutées :

- Désactivation des connexions MQTT anonymes.
- Utilisation d'un nom d'utilisateur et d'un mot de passe MQTT.
- Authentification de l'éditeur Node-RED.
- Utilisation du fichier `.env` pour les informations sensibles.
- Exclusion des fichiers contenant les données et les identifiants du dépôt Git.
- Le port PostgreSQL n'est pas exposé directement sur la machine hôte.

La communication MQTT n'utilise pas TLS dans ce projet. La sécurité mise en place reste donc une sécurité de base pour un environnement local de simulation.

---

**Projet réalisé dans le cadre du module Cloud Computing et IoT.**
