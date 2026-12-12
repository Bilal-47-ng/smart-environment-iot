
import json
import time
import threading
from pathlib import Path

import paho.mqtt.client as mqtt


# Configuration du projet
RACINE_PROJET = Path(__file__).resolve().parent.parent
FICHIER_ENV = RACINE_PROJET / ".env"

BROKER = "localhost"
PORT = 1884
SUJET_TEST = "smart-environment/test/connexion"

evenement_message = threading.Event()
message_attendu = None
erreur_connexion = None


def lire_configuration():
    """Lire les identifiants MQTT depuis le fichier .env."""
    configuration = {}

    with open(FICHIER_ENV, "r", encoding="utf-8") as fichier:
        for ligne in fichier:
            ligne = ligne.strip()

            if not ligne or ligne.startswith("#") or "=" not in ligne:
                continue

            cle, valeur = ligne.split("=", 1)
            configuration[cle.strip()] = valeur.strip().strip("\"'")

    utilisateur = configuration.get("MQTT_USERNAME")
    mot_de_passe = configuration.get("MQTT_PASSWORD")

    if not utilisateur or not mot_de_passe:
        raise ValueError("Identifiants MQTT absents du fichier .env")

    return utilisateur, mot_de_passe


def connexion_effectuee(client, donnees, drapeaux, code, proprietes):
    global erreur_connexion

    if code.is_failure:
        erreur_connexion = str(code)
        print(f"Échec de connexion : {code}")
        return

    print("Connexion MQTT réussie.")

    resultat, _ = client.subscribe(SUJET_TEST, qos=1)

    if resultat != mqtt.MQTT_ERR_SUCCESS:
        erreur_connexion = "Impossible de s'abonner au sujet MQTT."
        evenement_message.set()


def abonnement_effectue(client, donnees, identifiant, codes, proprietes):
    if any(code.is_failure for code in codes):
        print("Échec de l'abonnement MQTT.")
        return

    print("Abonnement MQTT réussi.")

    resultat = client.publish(
        SUJET_TEST,
        message_attendu,
        qos=1
    )

    if resultat.rc != mqtt.MQTT_ERR_SUCCESS:
        print("Échec de publication du message.")


def message_recu(client, donnees, message):
    contenu = message.payload.decode("utf-8")

    print(f"Message reçu sur {message.topic}.")

    if contenu == message_attendu:
        print("Le message reçu correspond au message envoyé.")
        evenement_message.set()


def tester_mqtt():
    global message_attendu

    utilisateur, mot_de_passe = lire_configuration()

    message_attendu = json.dumps({
        "test": "connexion_mqtt",
        "date": time.strftime("%Y-%m-%d %H:%M:%S")
    })

    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="smart-environment-test"
    )

    client.username_pw_set(utilisateur, mot_de_passe)

    client.on_connect = connexion_effectuee
    client.on_subscribe = abonnement_effectue
    client.on_message = message_recu

    try:
        print("Connexion au broker MQTT...")
        client.connect(BROKER, PORT, keepalive=60)
        client.loop_start()

        if not evenement_message.wait(timeout=10):
            if erreur_connexion:
                raise RuntimeError(erreur_connexion)

            raise TimeoutError("Aucun message reçu dans le délai prévu.")

        print("\nTest MQTT réussi : Publish + Subscribe.")

    finally:
        client.disconnect()
        client.loop_stop()


if __name__ == "__main__":
    try:
        tester_mqtt()
    except Exception as erreur:
        print(f"\nErreur : {erreur}")
        raise SystemExit(1)
