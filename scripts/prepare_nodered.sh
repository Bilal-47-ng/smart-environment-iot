
#!/bin/sh

set -eu

# Creation du repertoire de donnees Node-RED
mkdir -p nodered/data

# Restauration des fichiers du projet
cp -n nodered/flows.json nodered/data/flows.json
cp -n nodered/package.json nodered/data/package.json
cp -n nodered/package-lock.json nodered/data/package-lock.json

echo "Configuration Node-RED preparee."
echo "Les identifiants MQTT et PostgreSQL doivent etre configures dans Node-RED."
