const adminUsername = process.env.NODE_RED_ADMIN_USERNAME;
const adminPasswordHash = process.env.NODE_RED_ADMIN_PASSWORD_HASH;
const credentialSecret = process.env.NODE_RED_CREDENTIAL_SECRET;

if (!adminUsername || !adminPasswordHash || !credentialSecret) {
  throw new Error(
    "Configuration Node-RED incomplete : variables d'environnement manquantes.",
  );
}

module.exports = {
  adminAuth: {
    type: "credentials",
    users: [
      {
        username: adminUsername,
        password: adminPasswordHash,
        permissions: "*",
      },
    ],
  },

  credentialSecret,
};
