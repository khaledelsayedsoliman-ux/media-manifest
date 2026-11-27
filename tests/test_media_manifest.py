import hashlib
from pathlib import Path
import tempfile
import unittest
from media_manifest import build_manifest

class ManifestTests(unittest.TestCase):
    def test_empty_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            self.assertEqual(build_manifest(Path(folder))['files'], [])

    def test_hash_and_relative_nested_path(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'nested').mkdir()
            (root / 'nested' / 'clip.MP4').write_bytes(b'demo')
            result = build_manifest(root)
            self.assertEqual(result['file_count'], 1)
            self.assertEqual(result['files'][0], {'path': 'nested/clip.MP4', 'bytes': 4,
                'sha256': hashlib.sha256(b'demo').hexdigest()})

    def test_non_media_is_excluded(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / 'notes.txt').write_text('not media')
            self.assertEqual(build_manifest(Path(folder))['file_count'], 0)

    def test_sorted_and_repeatable(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ['z.wav', 'a.png']:
                (root / name).write_bytes(b'example')
            first = build_manifest(root)
            self.assertEqual(first, build_manifest(root))
            self.assertEqual([row['path'] for row in first['files']], ['a.png', 'z.wav'])

    def test_symlink_is_excluded(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'real.mp4').write_bytes(b'demo')
            (root / 'link.mp4').symlink_to(root / 'real.mp4')
            self.assertEqual(build_manifest(root)['file_count'], 1)

    def test_invalid_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                build_manifest(Path(folder) / 'missing')

if __name__ == '__main__':
    unittest.main()
