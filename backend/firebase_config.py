# backend/firebase_config.py
import os

try:
    import firebase_admin
    from firebase_admin import credentials, firestore

    cred_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS",
                          "credentials/tomorrow-service-account.json")
    if os.path.exists(cred_path):
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
        db = firestore.client()
    else:
        raise FileNotFoundError(f"Missing credentials at {cred_path}")

except Exception:
    # Minimal in-memory Firestore-ish stub for demo use
    class _Snap:

        def __init__(self, data):
            self._data = data

        def to_dict(self):
            return dict(self._data)

        @property
        def exists(self):
            return bool(self._data)

    class _Document:

        def __init__(self, bucket, key):
            self._bucket = bucket
            self._key = key

        def set(self, data, merge=False):
            if merge and self._key in self._bucket:
                self._bucket[self._key].update(data)
            else:
                self._bucket[self._key] = dict(data)

        def get(self):
            return _Snap(self._bucket.get(self._key, {}))

    class _Collection:

        def __init__(self, store, name):
            self._store = store
            self._name = name
            self._store.setdefault(name, {})

        def document(self, key):
            return _Document(self._store[self._name], key)

    class InMemoryDB:

        def __init__(self):
            self._store = {}

        def collection(self, name):
            return _Collection(self._store, name)

    db = InMemoryDB()
