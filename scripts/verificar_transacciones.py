"""Arranca MongoDB aislado y verifica commit y rollback de transacciones."""
import os
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from pymongo import MongoClient
from pymongo.errors import PyMongoError


def main():
    binary = os.environ.get('MONGOD_BINARY') or shutil.which('mongod')
    if not binary:
        raise SystemExit('Defina MONGOD_BINARY con la ruta completa a mongod.exe')
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    uri = f'mongodb://127.0.0.1:{port}/?directConnection=true'
    with tempfile.TemporaryDirectory(prefix='farmacia_mongo_test_') as directory:
        log = Path(directory) / 'mongodb.log'
        process = subprocess.Popen([binary, '--dbpath', directory, '--bind_ip', '127.0.0.1',
                                    '--port', str(port), '--replSet', 'farmacia_test',
                                    '--logpath', str(log)], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
        client = MongoClient(uri, serverSelectionTimeoutMS=1000)
        try:
            deadline = time.monotonic() + 45
            while True:
                try:
                    client.admin.command('ping')
                    break
                except PyMongoError:
                    if process.poll() is not None or time.monotonic() > deadline:
                        raise RuntimeError('MongoDB no arrancó: ' + (log.read_text(errors='replace')[-3000:] if log.exists() else 'sin log'))
                    time.sleep(.2)
            client.admin.command('replSetInitiate', {'_id': 'farmacia_test', 'members': [{'_id': 0, 'host': f'127.0.0.1:{port}'}]})
            while not client.admin.command('hello').get('isWritablePrimary'):
                if time.monotonic() > deadline:
                    raise RuntimeError('El replica set no eligió un primario a tiempo')
                time.sleep(.2)
            client.close()
            client = MongoClient(f'mongodb://127.0.0.1:{port}/?replicaSet=farmacia_test', serverSelectionTimeoutMS=5000)
            client.admin.command('ping')
            collection = client['prueba_transacciones']['verificacion']
            with client.start_session() as session:
                with session.start_transaction():
                    collection.insert_one({'_id': 'confirmado'}, session=session)
            with client.start_session() as session:
                session.start_transaction()
                collection.insert_one({'_id': 'cancelado'}, session=session)
                session.abort_transaction()
            assert collection.find_one({'_id': 'confirmado'}) is not None
            assert collection.find_one({'_id': 'cancelado'}) is None
            print('Replica set aislado: conexión, commit y rollback verificados.')
        finally:
            client.close()
            process.terminate()
            try:
                process.wait(timeout=20)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == '__main__':
    main()
