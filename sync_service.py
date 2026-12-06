"""Direct cloud orchestration; no provider desktop client needed."""
import hashlib
import os
from pathlib import Path
import tempfile
from core import Store, SyncError, read_snapshot, scan


def md5(path):
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


class CloudSync:
    def __init__(self, store, remote):
        self.store, self.remote = store, remote

    def pull(self):
        remote_index = self.remote.index()
        for name, item in remote_index.items():
            target = self.store.cloud / name
            if target.exists():
                read_snapshot(target)
                if item.get('md5Checksum') != md5(target):
                    raise SyncError('La copia local de una versión difiere de Drive. Se ha detenido la sincronización.')
                continue
            with tempfile.TemporaryDirectory(dir=self.store.local) as tmp:
                downloaded = Path(tmp) / name
                self.remote.download(item, downloaded)
                if item.get('md5Checksum') != md5(downloaded):
                    raise SyncError('La descarga no supera la comprobación de integridad.')
                read_snapshot(downloaded)
                os.replace(downloaded, target)
        self.store.history()  # Require all parents to be present before touching a save.
        return remote_index

    def push(self):
        # Topological order: parents are uploaded before children, not random UUID order.
        history = self.store.history()
        index = self.remote.index()
        done = set()
        def upload(key):
            if key in done:
                return
            info = history[key]
            for parent in info['parents']:
                upload(parent)
            path = self.store.cloud / (key + '.zip')
            if path.name in index:
                if index[path.name].get('md5Checksum') != md5(path):
                    raise SyncError('Drive contiene una versión diferente con el mismo identificador.')
            else:
                response = self.remote.upload(path)
                if response.get('md5Checksum') != md5(path):
                    raise SyncError('La subida no se ha podido verificar. Se conserva la copia local.')
            done.add(key)
        for key in history:
            upload(key)

    def sync(self):
        self.pull()
        self.store.sync()
        self.push()
        self.pull()  # Detect an overlapping publication from another computer.
        if len(self.store.heads(self.store.history())) > 1:
            raise SyncError('Otro equipo publicó un avance diferente. Abre Historial para elegir.')
        return 'Partida sincronizada y subida a Google Drive.'

    def finish_session(self):
        # Capture progress before any network request. A failed upload remains retryable.
        self.store.backup(scan(self.store.save))
        self.store.sync()
        return self.sync()

    def choose(self, snapshot_id=None):
        self.pull()
        self.store.choose(snapshot_id)
        self.push()
        self.pull()
        if len(self.store.heads(self.store.history())) > 1:
            raise SyncError('Otro equipo publicó durante la elección. Revisa el Historial.')
        return 'Elección guardada y subida a Google Drive.'
