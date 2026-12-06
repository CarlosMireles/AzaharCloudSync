import json
from pathlib import Path
import shutil
import tempfile
import unittest
import zipfile
from core import Store, SyncError, read_snapshot


class SyncTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cloud = self.root / 'cloud'
        self.a, self.b = self.make('a'), self.make('b')

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, name):
        save = self.root / name / 'save'
        save.mkdir(parents=True)
        return Store(save, self.cloud, self.root / name / 'local')

    def write(self, store, value):
        (store.save / 'game.dat').write_bytes(value)

    def value(self, store):
        return (store.save / 'game.dat').read_bytes()

    def seed(self):
        self.write(self.a, b'first')
        self.a.sync()
        self.b.sync()

    def test_roundtrip_and_backup(self):
        self.seed()
        self.write(self.b, b'second')
        self.b.sync()
        self.a.sync()
        self.assertEqual(self.value(self.a), b'second')
        self.assertTrue(any(read_snapshot(p)[1]['game.dat'] == b'first'
                            for p in (self.a.local / 'backups').glob('*.zip')))

    def test_online_conflict_never_overwrites(self):
        self.seed()
        self.write(self.a, b'A')
        self.a.sync()
        self.write(self.b, b'B')
        with self.assertRaises(SyncError):
            self.b.sync()
        self.assertEqual(self.value(self.b), b'B')
        self.b.choose()
        self.a.sync()
        self.assertEqual(self.value(self.a), b'B')

    def test_offline_divergence_and_resolution(self):
        self.seed()
        offline = self.root / 'offline'
        shutil.copytree(self.cloud, offline)
        b_offline = Store(self.b.save, offline, self.b.local)
        self.write(self.a, b'A-offline')
        self.a.sync()
        self.write(b_offline, b'B-offline')
        b_offline.sync()
        for p in offline.glob('*.zip'):
            shutil.copy2(p, self.cloud / p.name)
        with self.assertRaises(SyncError):
            self.a.sync()
        heads = self.a.heads(self.a.history())
        self.assertEqual(len(heads), 2)
        selected = next(i for i in heads if read_snapshot(self.cloud / (i + '.zip'))[1]['game.dat'] == b'B-offline')
        self.a.choose(selected)
        self.b.sync()
        self.assertEqual(self.value(self.a), b'B-offline')
        self.assertEqual(len(self.a.heads(self.a.history())), 1)

    def test_first_use_requires_explicit_choice(self):
        self.write(self.a, b'A')
        self.a.sync()
        self.write(self.b, b'B')
        with self.assertRaises(SyncError):
            self.b.sync()
        self.assertEqual(self.value(self.b), b'B')

    def test_restore_old_version_publishes_new_head(self):
        self.seed()
        first = self.a.state()['base']
        self.write(self.a, b'new')
        self.a.sync()
        self.a.choose(first)
        self.b.sync()
        self.assertEqual(self.value(self.b), b'first')
        self.assertEqual(len(self.a.history()), 3)

    def test_corrupt_zip_blocks_sync(self):
        self.seed()
        (self.cloud / 'broken.zip').write_bytes(b'invalid')
        with self.assertRaises(SyncError):
            self.a.sync()
        self.assertEqual(self.value(self.a), b'first')

    def test_missing_parent_blocks_sync(self):
        self.seed()
        initial = self.a.state()['base']
        self.write(self.a, b'new')
        self.a.sync()
        (self.cloud / (initial + '.zip')).unlink()
        with self.assertRaises(SyncError):
            self.b.sync()

    def test_path_overlap_rejected(self):
        with self.assertRaises(SyncError):
            Store(self.a.save, self.a.save / 'cloud', self.a.local)

    def test_empty_local_does_not_publish_deletion(self):
        self.seed()
        (self.a.save / 'game.dat').unlink()
        with self.assertRaises(SyncError):
            self.a.sync()

    def test_zip_path_traversal_rejected(self):
        path = self.cloud / ('1' * 32 + '.zip')
        with zipfile.ZipFile(path, 'w') as z:
            z.writestr('manifest.json', json.dumps({'schema': 1, 'id': path.stem,
                'parents': [], 'files': {'../outside': 'x'}, 'hash': 'x'}))
        with self.assertRaises(SyncError):
            read_snapshot(path)

    def test_same_content_does_not_create_duplicate(self):
        self.seed()
        self.a.sync()
        self.b.sync()
        self.assertEqual(len(self.a.history()), 1)


if __name__ == '__main__':
    unittest.main()
