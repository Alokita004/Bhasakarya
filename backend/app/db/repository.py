"""Typed internal Firestore access. Request handlers never expose generic mutations."""
import re
from collections.abc import Callable
from typing import Protocol, TypeVar

from google.api_core import exceptions
from google.auth.credentials import AnonymousCredentials
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter

from ..errors import unavailable

Record = dict
Result = TypeVar("Result")
COLLECTIONS = frozenset("""
employees plants warehouses equipment parts inventory suppliers supplier_parts equipment_parts compatible_parts
maintenance_tickets work_orders stock_reservations transfer_requests procurement_requests pending_actions
knowledge_documents audit_logs idempotency_keys voice_sessions voice_admission
""".split())
KEY = re.compile(r"[A-Za-z0-9][A-Za-z0-9_~-]{0,199}")


class Reader(Protocol):
    def get(self, collection: str, key: str) -> Record | None: ...
    def query(self, collection: str, **filters) -> list[tuple[str, Record]]: ...


class Transaction(Reader, Protocol):
    def create(self, collection: str, key: str, row: Record) -> None: ...
    def update(self, collection: str, key: str, fields: Record) -> None: ...


class Store(Reader, Protocol):
    def atomic(self, callback: Callable[[Transaction], Result]) -> Result: ...
    def ping(self) -> None: ...
    def close(self) -> None: ...


class FirestoreReader:
    def __init__(self, client, transaction=None):
        self.client = client
        self.transaction = transaction

    def collection(self, name):
        if name not in COLLECTIONS:
            raise ValueError("Unknown collection")
        return self.client.collection(name)

    def ref(self, collection, key):
        if not KEY.fullmatch(key):
            raise ValueError("Invalid document ID")
        return self.collection(collection).document(key)

    def get(self, collection, key):
        try:
            snapshot = self.ref(collection, key).get(transaction=self.transaction, retry=None, timeout=5)
        except exceptions.GoogleAPICallError as error:
            if self.transaction is not None:
                raise
            raise unavailable() from error
        return snapshot.to_dict() if snapshot.exists else None

    def query(self, collection, **filters):
        query = self.collection(collection)
        for field, value in filters.items():
            query = query.where(filter=FieldFilter(field, "==", value))
        try:
            return [(doc.id, doc.to_dict()) for doc in query.stream(transaction=self.transaction, retry=None, timeout=5)]
        except exceptions.GoogleAPICallError as error:
            if self.transaction is not None:
                raise
            raise unavailable() from error


class FirestoreTransaction(FirestoreReader):
    def create(self, collection, key, row):
        self.transaction.create(self.ref(collection, key), row)

    def update(self, collection, key, fields):
        self.transaction.update(self.ref(collection, key), fields)


class FirestoreStore(FirestoreReader):
    @classmethod
    def open(cls, settings):
        if settings.mode == "cloud":
            settings.validate_cloud()
            return cls(firestore.Client(project=settings.project, database="(default)"))
        settings.activate_local()
        return cls(firestore.Client(project=settings.project, credentials=AnonymousCredentials()))

    def ping(self):
        self.get("plants", "plant-a")

    def close(self):
        transport = getattr(self.client,"_transport",None)
        if transport is not None:
            transport.close()
        self.client.close()

    def atomic(self, callback):
        @firestore.transactional
        def execute(transaction):
            return callback(FirestoreTransaction(self.client, transaction))

        try:
            return execute(self.client.transaction(max_attempts=5))
        except (exceptions.GoogleAPICallError, ValueError) as error:
            if isinstance(error, ValueError) and not isinstance(error.__cause__, exceptions.Aborted):
                raise
            raise unavailable() from error
