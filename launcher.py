"""Validate executable paths and track Azahar and observed descendants."""
from pathlib import Path
import os
import plistlib
import sys
from core import SyncError


def command(emulator, game, platform=None):
    platform = platform or sys.platform
    if not str(emulator).strip() or not str(game).strip():
        raise SyncError('Selecciona Azahar y el archivo del juego.')
    emulator, game = Path(emulator).expanduser(), Path(game).expanduser()
    if not game.is_file():
        raise SyncError('El archivo del juego no existe.')
    if platform == 'darwin' and emulator.suffix.lower() == '.app':
        with (emulator / 'Contents' / 'Info.plist').open('rb') as stream:
            name = plistlib.load(stream)['CFBundleExecutable']
        if Path(name).name != name:
            raise SyncError('El paquete .app contiene un ejecutable inválido.')
        emulator = emulator / 'Contents' / 'MacOS' / name
    if not emulator.is_file():
        raise SyncError('El ejecutable de Azahar no existe.')
    if platform != 'win32' and not os.access(emulator, os.X_OK):
        raise SyncError('El ejecutable de Azahar no tiene permiso de ejecución.')
    return [str(emulator.resolve()), str(game.resolve())]


def ensure_closed():
    import psutil
    for process in psutil.process_iter(['name']):
        name = (process.info.get('name') or '').lower()
        if name in {'azahar', 'azahar.exe', 'azahar-qt', 'azahar-qt.exe', 'azahar-sdl', 'azahar-sdl.exe'}:
            raise SyncError('Azahar ya está abierto. Ciérralo antes de sincronizar o lanzar otra sesión.')


class GameProcess:
    def __init__(self, args):
        import psutil
        self.process = psutil.Popen(args)
        self.tracked = []

    def running(self):
        import psutil
        try:
            self.tracked.extend(self.process.children(recursive=True))
        except psutil.Error:
            pass
        if self.process.poll() is None:
            return True
        alive = []
        for proc in self.tracked:
            try:
                if proc.is_running() and proc.status() != psutil.STATUS_ZOMBIE:
                    alive.append(proc)
            except psutil.Error:
                pass
        self.tracked = alive
        return bool(alive)
