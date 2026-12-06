import hashlib
from pathlib import Path
import plistlib
import tempfile
import unittest
from core import Store, SyncError
from sync_service import CloudSync
from launcher import command
from google_drive import Drive


class MemoryDrive:
    def __init__(self):
        self.files = {}
        self.fail_upload = False
        self.fail_download = False
        self.order = []

    def index(self):
        return {k: {'name': k, 'md5Checksum': hashlib.md5(v).hexdigest()} for k, v in self.files.items()}

    def upload(self, path):
        if self.fail_upload:
            raise OSError('Sin conexión')
        self.files[path.name] = path.read_bytes()
        self.order.append(path.name)
        return self.index()[path.name]

    def download(self, item, target):
        if self.fail_download:
            raise OSError('Descarga interrumpida')
        target.write_bytes(self.files[item['name']])


class CloudTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.remote = MemoryDrive()
        self.a, self.b = self.make('a'), self.make('b')

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, name, remote=None):
        folder = self.root / name
        (folder / 'save').mkdir(parents=True)
        return CloudSync(Store(folder / 'save', folder / 'cache', folder / 'local'), remote or self.remote)

    def write(self, sync, value):
        (sync.store.save / 'main').write_bytes(value)

    def test_two_computers_direct_transfer(self):
        self.write(self.a, b'initial')
        self.a.sync()
        self.b.sync()
        self.write(self.b, b'progress')
        self.b.finish_session()
        self.a.sync()
        self.assertEqual((self.a.store.save / 'main').read_bytes(), b'progress')

    def test_failed_upload_preserves_progress_and_retries(self):
        self.write(self.a, b'initial')
        self.a.sync()
        self.write(self.a, b'progress')
        self.remote.fail_upload = True
        with self.assertRaises(OSError):
            self.a.finish_session()
        self.assertEqual(len(self.a.store.history()), 2)
        self.assertEqual(len(self.remote.files), 1)
        self.assertEqual((self.a.store.save / 'main').read_bytes(), b'progress')
        self.remote.fail_upload = False
        self.a.sync()
        self.b.sync()
        self.assertEqual((self.b.store.save / 'main').read_bytes(), b'progress')

    def test_download_failure_does_not_replace_save(self):
        self.write(self.a, b'remote')
        self.a.sync()
        self.write(self.b, b'local')
        self.remote.fail_download = True
        with self.assertRaises(OSError):
            self.b.sync()
        self.assertEqual((self.b.store.save / 'main').read_bytes(), b'local')

    def test_remote_modified_zip_rejected(self):
        self.write(self.a, b'initial')
        self.a.sync()
        name = next(iter(self.remote.files))
        self.remote.files[name] = b'corrupted'
        with self.assertRaises(SyncError):
            self.a.sync()

    def test_simultaneous_sessions_resolve_without_overwrite(self):
        self.write(self.a, b'initial')
        self.a.sync()
        self.b.sync()
        self.write(self.a, b'A')
        self.write(self.b, b'B')
        self.a.finish_session()
        with self.assertRaises(SyncError):
            self.b.finish_session()
        self.assertEqual((self.b.store.save / 'main').read_bytes(), b'B')
        self.b.choose()
        self.a.sync()
        self.assertEqual((self.a.store.save / 'main').read_bytes(), b'B')

    def test_multiple_games_have_independent_data(self):
        second_remote = MemoryDrive()
        second = self.make('second-game', second_remote)
        self.write(self.a, b'game-one')
        self.write(second, b'game-two')
        self.a.sync()
        second.sync()
        self.b.sync()
        self.assertEqual((self.b.store.save / 'main').read_bytes(), b'game-one')
        self.assertNotEqual(set(self.remote.files), set(second_remote.files))

    def test_upload_parents_first_on_retry(self):
        self.write(self.a, b'initial')
        self.a.store.sync()
        parent = self.a.store.state()['base']
        self.write(self.a, b'next')
        self.a.store.sync()
        self.a.push()
        self.assertEqual(self.remote.order[0], parent + '.zip')

    def test_windows_launch_accepts_spaces(self):
        exe, rom = self.root / 'Azahar test.exe', self.root / 'Game test.cci'
        exe.touch()
        rom.touch()
        self.assertEqual(command(str(exe), str(rom), 'win32'), [str(exe.resolve()), str(rom.resolve())])

    def test_macos_bundle_resolves_executable(self):
        app = self.root / 'Azahar.app'
        contents = app / 'Contents'
        binary = contents / 'MacOS' / 'azahar'
        binary.parent.mkdir(parents=True)
        binary.touch()
        binary.chmod(0o755)
        with (contents / 'Info.plist').open('wb') as stream:
            plistlib.dump({'CFBundleExecutable': 'azahar'}, stream)
        game = self.root / 'game.cci'
        game.touch()
        self.assertEqual(command(str(app), str(game), 'darwin')[0], str(binary.resolve()))

    def test_blank_launch_path_rejected(self):
        with self.assertRaises(SyncError):
            command('', '', 'win32')


class Request:
    def __init__(self, result):
        self.result = result

    def execute(self):
        return self.result


class FolderAPI:
    def __init__(self):
        self.entries = []

    def files(self):
        return self

    def list(self, **kwargs):
        query = kwargs['q']
        if "key='acs_root'" in query:
            matches = [x for x in self.entries if x['appProperties'].get('acs_root') == '1']
        else:
            import re
            profile = re.search(r"key='acs_profile' and value='([^']+)'", query)[1]
            matches = [x for x in self.entries if x['appProperties'].get('acs_profile') == profile]
        return Request({'files': matches})

    def create(self, body, fields):
        item = dict(body, id=str(len(self.entries) + 1))
        self.entries.append(item)
        return Request(item)


class FolderTests(unittest.TestCase):
    def test_one_root_and_one_subfolder_per_game(self):
        api = FolderAPI()
        first = Drive(api, 'inazuma-go-eur').folder()
        second = Drive(api, 'pokemon-x-eur').folder()
        self.assertEqual(Drive(api, 'inazuma-go-eur').folder(), first)
        self.assertNotEqual(first, second)
        self.assertEqual(len(api.entries), 3)
        self.assertEqual(api.entries[0]['name'], 'azahar')
        self.assertEqual(api.entries[1]['parents'], [api.entries[0]['id']])
        self.assertEqual(api.entries[2]['parents'], [api.entries[0]['id']])

    def test_duplicate_root_blocks_sync(self):
        api = FolderAPI()
        Drive(api, 'game').folder()
        api.entries.append(dict(api.entries[0], id='duplicate'))
        with self.assertRaises(SyncError):
            Drive(api, 'game').folder()
