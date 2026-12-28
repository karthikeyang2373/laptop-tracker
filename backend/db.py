import os
from functools import lru_cache

from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import PyMongoError

load_dotenv()


@lru_cache(maxsize=1)
def get_client():
    uri = os.getenv("MONGODB_URI", "").strip()
    if not uri or "<db_username>" in uri or "<db_password>" in uri:
        raise RuntimeError("Set a valid MONGODB_URI in the project-root .env file")
    return MongoClient(
        uri,
        serverSelectionTimeoutMS=8000,
        connectTimeoutMS=8000,
        tz_aware=True,
        appname="LAPTRACK",
    )


def get_database():
    name = os.getenv("MONGODB_DATABASE", "laptrack_db").strip()
    if not name:
        raise RuntimeError("MONGODB_DATABASE cannot be empty")
    return get_client()[name]


def close_client():
    client = get_client()
    client.close()
    get_client.cache_clear()
