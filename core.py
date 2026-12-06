"""Immutable, content-verified save snapshots; Python standard library only."""
import re
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import socket
import tempfile
import uuid
import zipfile
from datetime import datetime, timezone


class SyncError(Exception):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(files):
    return digest(json.dumps({k: digest(v) for k, v in sorted(files.items())},
                             sort_keys=True).encode())


def scan(folder):
    result = {}
    if Path(folder).is_symlink(): raise SyncError('La carpeta de partida no puede ser un enlace simbólico.')
    for path in sorted(Path(folder).rglob('*')):
        if path.is_symlink():
            raise SyncError('No se admiten enlaces simbólicos en la partida.')
        if path.name in {'.DS_Store', 'Thumbs.db', 'desktop.ini'}:
            continue
        if path.is_file():
            result[path.relative_to(folder).as_posix()] = path.read_bytes()
    return result


def atomic_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        temp.write_text(json.dumps(data, indent=2), encoding='utf-8')
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def write_snapshot(path, files, parents):
    info = {'schema': 1, 'id': uuid.uuid4().hex,
            'parents': sorted(parents), 'device': socket.gethostname(),
            'created': datetime.now(timezone.utc).isoformat(),
            'hash': fingerprint(files),
            'files': {k: digest(v) for k, v in files.items()}}
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    temp = path / (info['id'] + '.tmp')
    try:
        with zipfile.ZipFile(temp, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('manifest.json', json.dumps(info))
            for name, value in files.items():
                z.writestr('save/' + name, value)
        os.replace(temp, path / (info['id'] + '.zip'))
    finally:
        temp.unlink(missing_ok=True)
    return info


def read_snapshot(path):
    try:
        with zipfile.ZipFile(path) as z:
            if len(z.infolist()) > 10000 or sum(i.file_size for i in z.infolist()) > 256*1024*1024:
                raise ValueError('Archivo de guardado demasiado grande')
            if len(z.namelist()) != len(set(z.namelist())): raise ValueError('Entradas ZIP duplicadas')
            info = json.loads(z.read('manifest.json'))
            if info['schema'] != 1 or info['id'] != Path(path).stem:
                raise ValueError('Identificador o versión inválidos')
            files = {}
            case_names = set()
            for name, expected in info['files'].items():
                parts = PurePosixPath(name).parts
                if (not parts or name.startswith('/') or '\\' in name
                        or ':' in name or '..' in parts or '.' in parts
                        or any(p.endswith((' ','.')) or p.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*[f'COM{i}' for i in range(1,10)],*[f'LPT{i}' for i in range(1,10)]} for p in parts)
                        or name.casefold() in case_names):
                    raise ValueError('Ruta no portable o duplicada')
                case_names.add(name.casefold())
                value = z.read('save/' + name)
                if digest(value) != expected:
                    raise ValueError('Contenido alterado')
                files[name] = value
            if not files or fingerprint(files) != info['hash']:
                raise ValueError('Guardado vacío o huella inválida')
            if (not isinstance(info['parents'], list) or any(not isinstance(p,str) or not re.fullmatch(r'[0-9a-f]{32}',p) for p in info['parents'])):
                raise ValueError('Historial inválido')
            return info, files
    except (ValueError, KeyError, OSError, zipfile.BadZipFile) as exc:
        raise SyncError(f'No se puede verificar {Path(path).name}: {exc}') from exc


class Store:
    def __init__(self, save, cloud, local):
        self.save, self.cloud, self.local = [Path(p).expanduser().resolve()
                                             for p in (save, cloud, local)]
        paths = (self.save, self.cloud, self.local)
        for i, a in enumerate(paths):
            for b in paths[i + 1:]:
                if a == b or a in b.parents or b in a.parents:
                    raise SyncError('Partida, nube y datos locales deben ser carpetas separadas.')
        if not self.save.is_dir():
            raise SyncError('Selecciona la carpeta de guardado existente del juego.')
        self.cloud.mkdir(parents=True, exist_ok=True)
        self.local.mkdir(parents=True, exist_ok=True)
        self.state_path = self.local / 'state.json'

    def history(self):
        snapshots = {}
        for path in self.cloud.glob('*.zip'):
            info, _ = read_snapshot(path)
            if info['id'] in snapshots:
                raise SyncError('Copia duplicada: revisa los conflictos del cliente de nube.')
            snapshots[info['id']] = info
        for info in snapshots.values():
            if any(parent not in snapshots for parent in info['parents']):
                raise SyncError('Faltan versiones del historial. Espera a que termine la nube.')
        visiting, visited = set(), set()
        def visit(key):
            if key in visiting:
                raise SyncError('Historial cíclico inválido.')
            if key in visited:
                return
            visiting.add(key)
            for parent in snapshots[key]['parents']:
                visit(parent)
            visiting.remove(key)
            visited.add(key)
        for key in snapshots:
            visit(key)
        return snapshots

    @staticmethod
    def heads(history):
        parents = {p for s in history.values() for p in s['parents']}
        return set(history) - parents

    def state(self):
        return json.loads(self.state_path.read_text()) if self.state_path.exists() else {}

    def remember(self, info):
        atomic_json(self.state_path, {'base': info['id'], 'hash': info['hash']})

    def backup(self, files):
        if files:
            write_snapshot(self.local / 'backups', files, [])

    def install(self, files):
        before = scan(self.save)
        self.backup(before)
        stage = Path(tempfile.mkdtemp(prefix='.azahar-stage-', dir=self.save.parent))
        old = self.save.with_name('.azahar-old-' + uuid.uuid4().hex)
        try:
            for name, value in files.items():
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(value)
            if scan(self.save) != before:
                raise SyncError('La partida cambió durante la operación. Cierra Azahar.')
            os.replace(self.save, old)
            try:
                os.replace(stage, self.save)
            except BaseException:
                os.replace(old, self.save)
                raise
            shutil.rmtree(old)
        finally:
            if stage.exists():
                shutil.rmtree(stage)

    def sync(self):
        history = self.history()
        heads = self.heads(history)
        files = scan(self.save)
        current = fingerprint(files)
        state = self.state()
        if len(heads) > 1:
            raise SyncError('Hay partidas divergentes. Selecciona una en Historial para resolver.')
        if not heads:
            if state:
                raise SyncError('El historial remoto no está disponible. Comprueba la carpeta de nube.')
            if not files:
                raise SyncError('No hay partida. Guarda dentro del juego antes de sincronizar.')
            self.backup(files)
            info = write_snapshot(self.cloud, files, [])
            self.remember(info)
            return 'Primera copia creada en la carpeta de nube.'
        head = history[next(iter(heads))]
        if current == head['hash']:
            self.remember(head)
            return 'La partida coincide con la copia disponible.'
        if not state:
            if not files:
                _, remote = read_snapshot(self.cloud / (head['id'] + '.zip'))
                self.install(remote)
                self.remember(head)
                return 'Partida descargada e instalada.'
            raise SyncError('Primer uso: las partidas difieren. Elige la copia remota en Historial '
                            'o conserva la local con el botón correspondiente.')
        if state.get('base') not in history:
            raise SyncError('Falta la versión base. Espera a que termine la sincronización de nube.')
        if head['id'] == state['base']:
            if not files:
                raise SyncError('La partida local está vacía; no se publicará un borrado.')
            self.backup(files)
            info = write_snapshot(self.cloud, files, [head['id']])
            self.remember(info)
            return 'Nueva versión escrita en la carpeta de nube.'
        if current == state['hash']:
            _, remote = read_snapshot(self.cloud / (head['id'] + '.zip'))
            self.install(remote)
            self.remember(head)
            return 'Partida remota instalada; copia local anterior respaldada.'
        raise SyncError('La partida cambió aquí y en otro equipo. Elige qué avance conservar.')

    def choose(self, snapshot_id=None):
        history = self.history()
        if snapshot_id:
            if snapshot_id not in history:
                raise SyncError('La versión seleccionada ya no está disponible.')
            _, files = read_snapshot(self.cloud / (snapshot_id + '.zip'))
            self.install(files)
        else:
            files = scan(self.save)
            if not files:
                raise SyncError('No hay partida local que conservar.')
            self.backup(files)
        info = write_snapshot(self.cloud, files, self.heads(history))
        self.remember(info)
        return 'Elección guardada como nueva versión. Espera a que el cliente de nube termine.'
