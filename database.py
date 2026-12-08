import os
from pymongo import MongoClient
from pymongo.errors import PyMongoError

MONGO_URI = os.getenv('MONGO_URI', 'mongodb://127.0.0.1:27017/')
MONGO_DB = os.getenv('MONGO_DB', 'BD_Farmacia')
client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)

def dbConnection():
    try:
        client.admin.command('ping')
        db = client[MONGO_DB]
        return db
    except PyMongoError as e:
        raise RuntimeError(
            'No se pudo conectar a MongoDB. Comprueba que MongoDB Server esté activo '
            'y que MONGO_URI sea correcta.'
        ) from e

def obtenerColecciones():
    db = dbConnection()
    if db is not None:
        return {
            'productos': db['productos'],
            'carritos': db['carritos'],
            'ventas': db['ventas'],
            'notificaciones': db['notificaciones']
        }
    return None
