import hashlib
from pathlib import Path
import tempfile
import unittest
import contextlib
import io
import json
import media_manifest as mm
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



def run_cli(*args):
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            code = mm.main(list(map(str, args)))
        except SystemExit as exit_:
            code = exit_.code
    return code, out.getvalue(), err.getvalue()


def make_folder(root, files):
    for name, data in files.items():
        target = Path(root) / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


class ExtensionTests(unittest.TestCase):
    def test_normalize_adds_dot_and_lowercases(self):
        result = mm.normalize_extensions(['M4A, .FLAC', ' '])
        self.assertIn('.m4a', result)
        self.assertIn('.flac', result)
        self.assertTrue(mm.MEDIA_EXTENSIONS <= result)

    def test_extra_extension_is_included(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, {'song.flac': b'x', 'clip.mp4': b'y'})
            self.assertEqual(build_manifest(Path(folder))['file_count'], 1)
            both = build_manifest(Path(folder), mm.normalize_extensions(['flac']))
            self.assertEqual(both['file_count'], 2)


class CompareTests(unittest.TestCase):
    def test_added_removed_changed_unchanged(self):
        with tempfile.TemporaryDirectory() as before, tempfile.TemporaryDirectory() as after:
            make_folder(before, {'same.mp4': b'1', 'edit.wav': b'a', 'gone.png': b'g'})
            make_folder(after, {'same.mp4': b'1', 'edit.wav': b'b', 'new.jpg': b'n'})
            diff = mm.compare_manifests(build_manifest(Path(before)), build_manifest(Path(after)))
            self.assertEqual(diff['added'], ['new.jpg'])
            self.assertEqual(diff['removed'], ['gone.png'])
            self.assertEqual(diff['changed'], ['edit.wav'])
            self.assertEqual(diff['unchanged'], ['same.mp4'])

    def test_identical_folders_have_no_differences(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, {'a.mp3': b'1'})
            manifest = build_manifest(Path(folder))
            diff = mm.compare_manifests(manifest, manifest)
            self.assertEqual((diff['added'], diff['removed'], diff['changed']), ([], [], []))


class LoadTests(unittest.TestCase):
    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, {'a.mp3': b'1'})
            saved = Path(folder) / 'saved.json'
            saved.write_text(json.dumps(build_manifest(Path(folder))))
            self.assertEqual(mm.load_manifest(saved)['file_count'], 1)

    def test_rejects_bad_json_and_bad_shape(self):
        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder) / 'bad.json'
            bad.write_text('{not json')
            with self.assertRaises(ValueError):
                mm.load_manifest(bad)
            bad.write_text(json.dumps({'schema_version': 2, 'files': []}))
            with self.assertRaises(ValueError):
                mm.load_manifest(bad)
            bad.write_text(json.dumps({'schema_version': 1, 'files': [{'path': 'a'}]}))
            with self.assertRaises(ValueError):
                mm.load_manifest(bad)


class ReportTests(unittest.TestCase):
    def test_format_size(self):
        self.assertEqual(mm.format_size(5), '5 B')
        self.assertEqual(mm.format_size(2048), '2.0 KB')
        self.assertEqual(mm.format_size(3 * 1024 * 1024), '3.0 MB')

    def test_report_lists_types_and_largest(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, {'a.mp4': b'x' * 3000, 'b.mp4': b'x' * 10, 'c.wav': b'x' * 20})
            text = mm.format_report(build_manifest(Path(folder)))
            self.assertIn('Files: 3', text)
            self.assertIn('.mp4', text)
            self.assertIn('.wav', text)
            self.assertIn('a.mp4', text.split('Largest:')[1].splitlines()[1])

    def test_report_for_empty_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            text = mm.format_report(build_manifest(Path(folder)))
            self.assertEqual(text.splitlines()[0], 'Files: 0')


class CliTests(unittest.TestCase):
    def test_default_prints_json(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, {'a.mp3': b'1'})
            code, out, _ = run_cli(folder)
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)['file_count'], 1)

    def test_report_flag(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, {'a.mp3': b'1'})
            code, out, _ = run_cli(folder, '--report')
            self.assertEqual(code, 0)
            self.assertIn('Files: 1', out)

    def test_ext_flag(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, {'a.flac': b'1'})
            _, out, _ = run_cli(folder, '--ext', 'flac')
            self.assertEqual(json.loads(out)['file_count'], 1)

    def test_verify_clean_then_changed(self):
        with tempfile.TemporaryDirectory() as folder, tempfile.TemporaryDirectory() as saved_dir:
            make_folder(folder, {'a.mp3': b'1'})
            saved = Path(saved_dir) / 'm.json'
            saved.write_text(run_cli(folder)[1])
            code, out, _ = run_cli(folder, '--verify', saved)
            self.assertEqual(code, 0)
            self.assertIn('1 unchanged', out)
            (Path(folder) / 'a.mp3').write_bytes(b'2')
            (Path(folder) / 'b.mp3').write_bytes(b'3')
            code, out, _ = run_cli(folder, '--verify', saved)
            self.assertEqual(code, 1)
            self.assertIn('Changed: a.mp3', out)
            self.assertIn('Added: b.mp3', out)

    def test_verify_with_bad_manifest_exits_2(self):
        with tempfile.TemporaryDirectory() as folder:
            bad = Path(folder) / 'bad.json'
            bad.write_text('nope')
            code, _, err = run_cli(folder, '--verify', bad)
            self.assertEqual(code, 2)
            self.assertIn('Cannot build manifest', err)

    def test_missing_folder_exits_1(self):
        with tempfile.TemporaryDirectory() as folder:
            code, _, err = run_cli(Path(folder) / 'missing')
            self.assertEqual(code, 1)
            self.assertIn('existing directory', err)

    def test_verify_and_report_are_exclusive(self):
        with tempfile.TemporaryDirectory() as folder:
            code, _, _ = run_cli(folder, '--report', '--verify', Path(folder) / 'x.json')
            self.assertEqual(code, 2)


if __name__ == '__main__':
    unittest.main()

class DuplicatesTests(unittest.TestCase):
    def test_find_duplicates_groups_and_wasted_bytes(self):
        rows = [
            {'path': 'a.mp3', 'bytes': 100, 'sha256': 'x'},
            {'path': 'b.mp3', 'bytes': 100, 'sha256': 'x'},
            {'path': 'c.mp3', 'bytes': 50, 'sha256': 'y'},
            {'path': 'd.mp3', 'bytes': 10, 'sha256': 'z'},
            {'path': 'e.mp3', 'bytes': 10, 'sha256': 'z'},
            {'path': 'f.mp3', 'bytes': 10, 'sha256': 'z'},
        ]
        groups = mm.find_duplicates({'files': rows})
        self.assertEqual(len(groups), 2)
        self.assertEqual(groups[0]['sha256'], 'x')
        self.assertEqual(groups[0]['wasted'], 100)
        self.assertEqual(groups[0]['paths'], ['a.mp3', 'b.mp3'])
        self.assertEqual(groups[1]['sha256'], 'z')
        self.assertEqual(groups[1]['wasted'], 20)
        self.assertEqual(len(groups[1]['paths']), 3)

    def test_find_duplicates_empty_when_all_unique(self):
        rows = [{'path': 'a.mp3', 'bytes': 1, 'sha256': 'x'},
                {'path': 'b.mp3', 'bytes': 1, 'sha256': 'y'}]
        self.assertEqual(mm.find_duplicates({'files': rows}), [])

    def test_format_dupes_empty(self):
        self.assertEqual(mm.format_dupes([]), 'No duplicates found.')


class DupesCliTests(unittest.TestCase):
    def test_dupes_lists_identical_files_and_exits_1(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, {'a.mp3': b'same', 'b.mp3': b'same', 'c.mp3': b'diff'})
            code, out, _ = run_cli(folder, '--dupes')
            self.assertEqual(code, 1)
            self.assertIn('1 duplicate set', out)
            self.assertIn('a.mp3', out)
            self.assertIn('b.mp3', out)
            self.assertNotIn('c.mp3\n', out)

    def test_dupes_clean_folder_exits_0(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, {'a.mp3': b'1', 'b.mp3': b'2'})
            code, out, _ = run_cli(folder, '--dupes')
            self.assertEqual(code, 0)
            self.assertIn('No duplicates found.', out)

    def test_dupes_reports_wasted_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, {'a.mp4': b'x' * 2048, 'b.mp4': b'x' * 2048})
            code, out, _ = run_cli(folder, '--dupes')
            self.assertEqual(code, 1)
            self.assertIn('2.0 KB wasted by duplicates', out)

    def test_dupes_is_mutually_exclusive_with_verify(self):
        with tempfile.TemporaryDirectory() as folder:
            make_folder(folder, {'a.mp3': b'1'})
            code, _, err = run_cli(folder, '--dupes', '--verify', 'm.json')
            self.assertEqual(code, 2)
            self.assertIn('not allowed with argument', err)
