from pymongo import MongoClient

MONGO_URI = 'mongodb://localhost:27017/'

def dbConnection():
    try:
        client = MongoClient(MONGO_URI)
        db = client["BD_Farmacia"]
        return db
    except Exception as e:
        print('Error de conexión con la base de datos:', e)
        return None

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