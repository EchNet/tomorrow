import os
import firebase_admin
from firebase_admin import credentials, firestore

# Load service account JSON from an env var or file
cred_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON")
# or: cred = credentials.Certificate("path/to/serviceAccountKey.json")
cred = credentials.Certificate(json.loads(cred_json))
firebase_admin.initialize_app(cred)
db = firestore.client()
