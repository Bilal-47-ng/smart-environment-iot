
import os
import json
from pathlib import Path
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


# 1. Chargement de la configuration

RACINE_PROJET = Path(__file__).resolve().parent.parent
FICHIER_ENV = RACINE_PROJET / ".env"


def charger_configuration():
    """Charger les variables du fichier .env."""

    if not FICHIER_ENV.exists():
        return

    with open(FICHIER_ENV, "r", encoding="utf-8") as fichier:
        for ligne in fichier:
            ligne = ligne.strip()

            if not ligne or ligne.startswith("#") or "=" not in ligne:
                continue

            cle, valeur = ligne.split("=", 1)

            os.environ.setdefault(
                cle.strip(),
                valeur.strip().strip("\"'")
            )


charger_configuration()


# 2. Configuration MQTT

BROKER_MQTT = os.getenv("MQTT_HOST", "localhost")
PORT_MQTT = int(os.getenv("MQTT_PORT", "1884"))

UTILISATEUR_MQTT = os.getenv("MQTT_USERNAME")
MOT_DE_PASSE_MQTT = os.getenv("MQTT_PASSWORD")

SUJET_ENTREE = "smart-environment/rooms/+/measurements"
SUJET_SORTIE = "smart-environment/gateway/measurements"

if not UTILISATEUR_MQTT or not MOT_DE_PASSE_MQTT:
    raise ValueError(
        "Les identifiants MQTT sont absents du fichier .env"
    )


# 3. Seuils de surveillance

SEUILS = {
    "temperature": {
        "warning": 30,
        "critical": 35,
    },
    "humidity": {
        "warning": 70,
        "critical": 80,
    },
    "co2": {
        "warning": 1000,
        "critical": 1500,
    },
}


# 4. Validation des mesures

def valider_mesures(mesures):

    if not isinstance(mesures, dict):
        return False

    champs_obligatoires = [
        "room_id",
        "timestamp",
        "temperature",
        "humidity",
        "co2",
        "occupancy",
        "ventilation_on",
    ]

    for champ in champs_obligatoires:
        if champ not in mesures:
            print(f"[VALIDATION] Champ manquant : {champ}")
            return False

    if mesures["room_id"] not in ["room_a", "room_b", "room_c"]:
        print("[VALIDATION] Identifiant de salle invalide.")
        return False

    champs_numeriques = [
        "temperature",
        "humidity",
        "co2",
        "occupancy",
    ]

    for champ in champs_numeriques:
        valeur = mesures[champ]

        if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
            print(f"[VALIDATION] Valeur numerique invalide : {champ}")
            return False

    if not isinstance(mesures["ventilation_on"], bool):
        print("[VALIDATION] Etat de ventilation invalide.")
        return False

    if not 15 <= mesures["temperature"] <= 40:
        print("[VALIDATION] Temperature hors limites.")
        return False

    if not 20 <= mesures["humidity"] <= 90:
        print("[VALIDATION] Humidite hors limites.")
        return False

    if not 400 <= mesures["co2"] <= 2500:
        print("[VALIDATION] CO2 hors limites.")
        return False

    if mesures["occupancy"] < 0:
        print("[VALIDATION] Occupation invalide.")
        return False

    return True


# 5. Analyse locale (Edge Processing)

def analyser_mesures(mesures):

    alertes = []

    for parametre, seuil in SEUILS.items():

        valeur = mesures[parametre]

        if valeur > seuil["critical"]:

            alertes.append({
                "type": parametre,
                "niveau": "CRITICAL",
                "valeur": valeur,
            })

        elif valeur > seuil["warning"]:

            alertes.append({
                "type": parametre,
                "niveau": "WARNING",
                "valeur": valeur,
            })

    if any(
        alerte["niveau"] == "CRITICAL"
        for alerte in alertes
    ):
        statut = "CRITICAL"

    elif alertes:
        statut = "WARNING"

    else:
        statut = "NORMAL"

    donnees_traitees = {
        **mesures,
        "status": statut,
        "alerts": alertes,
        "processed_at": datetime.now(timezone.utc).isoformat(),
    }

    return donnees_traitees


# 6. Reception et traitement MQTT

def recevoir_mesure(client, donnees, message):

    try:
        mesures = json.loads(message.payload.decode("utf-8"))

        if not valider_mesures(mesures):
            print("[GATEWAY] Mesure rejetee.")
            return

        donnees_traitees = analyser_mesures(mesures)

        resultat = client.publish(
            SUJET_SORTIE,
            json.dumps(donnees_traitees),
            qos=1,
        )

        if resultat.rc != mqtt.MQTT_ERR_SUCCESS:
            print("[GATEWAY] Erreur lors de la publication.")
            return

        nom_salle = donnees_traitees["room_id"]
        statut = donnees_traitees["status"]

        print(
            f"[GATEWAY] {nom_salle} | "
            f"Temperature: {mesures['temperature']} C | "
            f"Humidity: {mesures['humidity']} % | "
            f"CO2: {mesures['co2']} ppm | "
            f"Status: {statut}"
        )

        for alerte in donnees_traitees["alerts"]:
            print(
                f"[ALERTE] {nom_salle} | "
                f"{alerte['type']} = {alerte['valeur']} | "
                f"{alerte['niveau']}"
            )

    except (json.JSONDecodeError, UnicodeDecodeError):
        print("[GATEWAY] Message JSON invalide.")

    except Exception as erreur:
        print(f"[GATEWAY] Erreur de traitement : {erreur}")


# 7. Connexion au Broker MQTT

def connecter_au_broker(
    client,
    donnees,
    drapeaux,
    code,
    proprietes
):

    if code.is_failure:
        print(f"[MQTT] Echec de connexion : {code}")
        return

    resultat, identifiant = client.subscribe(
        SUJET_ENTREE,
        qos=1
    )

    if resultat == mqtt.MQTT_ERR_SUCCESS:
        print(
            f"[MQTT] Connecte au broker : "
            f"{BROKER_MQTT}:{PORT_MQTT}"
        )
        print(f"[MQTT] Abonnement : {SUJET_ENTREE}")
        print(f"[MQTT] Publication : {SUJET_SORTIE}")

    else:
        print("[MQTT] Erreur lors de l'abonnement.")


# 8. Creation du client MQTT

client_mqtt = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id="python-gateway",
)

client_mqtt.username_pw_set(
    UTILISATEUR_MQTT,
    MOT_DE_PASSE_MQTT
)

client_mqtt.on_connect = connecter_au_broker
client_mqtt.on_message = recevoir_mesure


# 9. Programme principal

def demarrer_gateway():

    print("=" * 45)
    print("PYTHON GATEWAY - EDGE PROCESSING")
    print(f"Broker MQTT : {BROKER_MQTT}:{PORT_MQTT}")
    print("=" * 45)

    try:
        client_mqtt.connect(
            BROKER_MQTT,
            PORT_MQTT,
            keepalive=60
        )

        print("[GATEWAY] En attente des mesures...")
        client_mqtt.loop_forever()

    except KeyboardInterrupt:
        print("\n[GATEWAY] Arret demande.")

    except Exception as erreur:
        print(f"[ERREUR] {erreur}")

    finally:
        client_mqtt.disconnect()
        print("[GATEWAY] Deconnecte.")


if __name__ == "__main__":
    demarrer_gateway()
