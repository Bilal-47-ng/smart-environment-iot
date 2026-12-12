
import os
import json
import time
import random
import threading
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


# 2. Configuration de la salle

ID_SALLE = os.getenv("ROOM_ID", "room_a")

SALLES = {
    "room_a": {
        "occupation": 8,
        "exposition_soleil": 0.9,
        "debit_ventilation": 0.2,
    },
    "room_b": {
        "occupation": 5,
        "exposition_soleil": 0.5,
        "debit_ventilation": 0.5,
    },
    "room_c": {
        "occupation": 2,
        "exposition_soleil": 0.2,
        "debit_ventilation": 0.9,
    },
}

if ID_SALLE not in SALLES:
    raise ValueError(f"Salle inconnue : {ID_SALLE}")

CONFIGURATION = SALLES[ID_SALLE]


# 3. Configuration MQTT

BROKER_MQTT = os.getenv("MQTT_HOST", "localhost")
PORT_MQTT = int(os.getenv("MQTT_PORT", "1884"))

UTILISATEUR_MQTT = os.getenv("MQTT_USERNAME")
MOT_DE_PASSE_MQTT = os.getenv("MQTT_PASSWORD")

INTERVALLE_ENVOI = 5

if not UTILISATEUR_MQTT or not MOT_DE_PASSE_MQTT:
    raise ValueError(
        "Les identifiants MQTT sont absents du fichier .env"
    )

SUJET_MESURES = (
    f"smart-environment/rooms/{ID_SALLE}/measurements"
)

SUJET_COMMANDES = (
    f"smart-environment/rooms/{ID_SALLE}/commands"
)


# 4. Etat de la ventilation et de la connexion

VENTILATION_ACTIVE = False

CONNEXION_MQTT = threading.Event()


# 5. Generation des mesures

def generer_mesures():

    occupation = CONFIGURATION["occupation"]
    exposition_soleil = CONFIGURATION["exposition_soleil"]
    debit_ventilation = CONFIGURATION["debit_ventilation"]

    # Simulation de la temperature
    temperature = (
        20
        + exposition_soleil * 7
        + occupation * 0.3
        + random.uniform(-1, 1)
    )

    # Simulation de l'humidite
    humidite = (
        45
        + occupation * 0.8
        + random.uniform(-5, 5)
    )

    # Simulation du CO2
    co2 = (
        420
        + occupation * 85
        + random.randint(-30, 30)
    )

    # Effet de la ventilation
    if VENTILATION_ACTIVE:
        temperature -= debit_ventilation * 2
        humidite -= debit_ventilation * 5
        co2 -= debit_ventilation * 150

    # Limitation des valeurs
    temperature = round(max(15, min(40, temperature)), 2)
    humidite = round(max(20, min(90, humidite)), 2)
    co2 = max(400, min(2500, co2))

    mesures = {
        "room_id": ID_SALLE,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperature": temperature,
        "humidity": round(humidite, 2),
        "co2": co2,
        "occupancy": occupation,
        "ventilation_on": VENTILATION_ACTIVE,
    }

    return mesures


# 6. Reception des commandes MQTT

def recevoir_commande(client, donnees, message):

    global VENTILATION_ACTIVE

    try:
        commande = json.loads(
            message.payload.decode("utf-8")
        )

        if not isinstance(commande, dict):
            print("[MQTT] Commande invalide.")
            return

        if "ventilation" not in commande:
            print("[MQTT] Commande invalide : ventilation absente.")
            return

        valeur = commande["ventilation"]

        if not isinstance(valeur, bool):
            print("[MQTT] La valeur de ventilation doit etre booleenne.")
            return

        VENTILATION_ACTIVE = valeur

        etat = "ACTIVE" if valeur else "DESACTIVEE"

        print(f"[VENTILATION] {ID_SALLE} : {etat}")

    except (json.JSONDecodeError, UnicodeDecodeError):
        print("[MQTT] Impossible de lire la commande recue.")


# 7. Connexion au Broker MQTT

def connecter_au_broker(
    client,
    donnees,
    drapeaux,
    code,
    proprietes
):

    if code.is_failure:
        CONNEXION_MQTT.clear()
        print(f"[MQTT] Echec de connexion : {code}")
        return

    resultat, identifiant = client.subscribe(
        SUJET_COMMANDES,
        qos=1
    )

    if resultat == mqtt.MQTT_ERR_SUCCESS:
        CONNEXION_MQTT.set()

        print(
            f"[MQTT] Connecte au broker : "
            f"{BROKER_MQTT}:{PORT_MQTT}"
        )
        print(f"[MQTT] Abonnement : {SUJET_COMMANDES}")

    else:
        CONNEXION_MQTT.clear()
        print("[MQTT] Erreur lors de l'abonnement.")


def deconnecter_du_broker(
    client,
    donnees,
    drapeaux,
    code,
    proprietes
):

    CONNEXION_MQTT.clear()

    print("[MQTT] Connexion interrompue.")


# 8. Creation du client MQTT

client_mqtt = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id=f"simulateur-{ID_SALLE}"
)

client_mqtt.username_pw_set(
    UTILISATEUR_MQTT,
    MOT_DE_PASSE_MQTT
)

client_mqtt.on_connect = connecter_au_broker
client_mqtt.on_disconnect = deconnecter_du_broker
client_mqtt.on_message = recevoir_commande


# 9. Programme principal

def demarrer_simulateur():

    connexion_demarre = False

    print("=" * 45)
    print(f"SIMULATEUR : {ID_SALLE}")
    print(f"Broker MQTT : {BROKER_MQTT}:{PORT_MQTT}")
    print(f"Sujet mesures : {SUJET_MESURES}")
    print(f"Sujet commandes : {SUJET_COMMANDES}")
    print("=" * 45)

    try:
        client_mqtt.connect(
            BROKER_MQTT,
            PORT_MQTT,
            keepalive=60
        )

        client_mqtt.loop_start()
        connexion_demarre = True

        print("[MQTT] Attente de la connexion...")

        if not CONNEXION_MQTT.wait(timeout=15):
            raise TimeoutError(
                "Impossible de se connecter au broker MQTT."
            )

        while True:

            if not CONNEXION_MQTT.is_set():
                print("[MQTT] Attente du retablissement de la connexion...")
                time.sleep(1)
                continue

            mesures = generer_mesures()
            donnees_json = json.dumps(mesures)

            resultat = client_mqtt.publish(
                SUJET_MESURES,
                donnees_json,
                qos=1
            )

            if resultat.rc == mqtt.MQTT_ERR_SUCCESS:

                resultat.wait_for_publish(timeout=5)

                if resultat.is_published():

                    print(
                        f"[{ID_SALLE}] "
                        f"Temperature: {mesures['temperature']} C | "
                        f"Humidity: {mesures['humidity']} % | "
                        f"CO2: {mesures['co2']} ppm | "
                        f"Ventilation: {VENTILATION_ACTIVE}"
                    )

                else:
                    print("[MQTT] Delai depasse lors de la publication.")

            else:
                print("[MQTT] Erreur lors de l'envoi des mesures.")

            time.sleep(INTERVALLE_ENVOI)

    except KeyboardInterrupt:
        print("\n[SIMULATEUR] Arret demande.")

    except Exception as erreur:
        print(f"[ERREUR] {erreur}")

    finally:
        CONNEXION_MQTT.clear()

        if connexion_demarre:
            client_mqtt.disconnect()
            client_mqtt.loop_stop()

        print("[SIMULATEUR] Deconnecte.")


if __name__ == "__main__":
    demarrer_simulateur()
