# MongoDB local para transacciones

Las transacciones requieren un replica set. El servidor existente en el puerto 27017 permanece sin cambios. Para una instancia separada de desarrollo, crear una carpeta vacía y ejecutar en PowerShell:

```powershell
New-Item -ItemType Directory -Force C:\mongo-farmacia-replica
& 'C:\Program Files\MongoDB\Server\9.0\bin\mongod.exe' --replSet farmacia --bind_ip 127.0.0.1 --port 27018 --dbpath C:\mongo-farmacia-replica
```

En otra terminal, con PyMongo instalado en el entorno del proyecto, inicializar una sola vez:

```powershell
.\.venv\Scripts\python.exe -c "from pymongo import MongoClient; c=MongoClient('mongodb://127.0.0.1:27018/?directConnection=true'); print(c.admin.command('replSetInitiate', {'_id':'farmacia','members':[{'_id':0,'host':'127.0.0.1:27018'}]}))"
$env:MONGO_URI='mongodb://127.0.0.1:27018/?replicaSet=farmacia'
```

Esta instancia usa datos separados de `BD_Farmacia` en 27017; no copia ni migra datos existentes. Para el entorno de pruebas aislado, ajustar la ruta y ejecutar:

```powershell
$env:MONGOD_BINARY='C:\Program Files\MongoDB\Server\9.0\bin\mongod.exe'
.\.venv\Scripts\python.exe scripts\verificar_transacciones.py
```

El script usa un puerto libre y una carpeta temporal, inicia su propio replica set, comprueba commit y rollback y lo apaga. No afecta el servidor de desarrollo. Si falla el arranque, revisar la ruta de `mongod`, permisos de escritura y disponibilidad del puerto; si no se elige primario, comprobar que la dirección `127.0.0.1` y el puerto anunciado coincidan. `AlreadyInitialized` significa que el directorio ya tiene configuración de replica set: no reinicializar ni borrar datos sin revisarlos. Mantener la terminal de mongod abierta durante su uso.
