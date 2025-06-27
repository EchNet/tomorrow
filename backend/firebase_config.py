import os
import firebase_admin
from firebase_admin import credentials, firestore

cred = credentials.Certificate("credentials/tomorrow-service-account.json")
firebase_admin.initialize_app(cred)
db = firestore.client()
