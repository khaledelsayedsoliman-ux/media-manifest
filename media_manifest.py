"""Build, verify and summarise SHA-256 manifests of local media files.

No network calls and no third-party packages. Source files are never changed.
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

__version__ = '1.1.0'

MEDIA_EXTENSIONS = {'.mp4', '.mov', '.webm', '.mp3', '.wav', '.png', '.jpg', '.jpeg'}


def normalize_extensions(extra=None):
    """Return the default extensions plus any extra ones, lower-case with a dot."""
    result = set(MEDIA_EXTENSIONS)
    for item in extra or []:
        for part in item.split(','):
            part = part.strip().lower()
            if part:
                result.add(part if part.startswith('.') else '.' + part)
    return result


def build_manifest(root, extensions=None):
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError('Input must be an existing directory')
    allowed = set(extensions) if extensions is not None else MEDIA_EXTENSIONS
    files = []
    for path in sorted(root.rglob('*')):
        # Do not follow symlinks or include files outside the selected folder.
        if path.is_symlink() or not path.is_file() or path.suffix.lower() not in allowed:
            continue
        resolved = path.resolve()
        if root not in resolved.parents:
            continue
        digest = hashlib.sha256()
        with path.open('rb') as source:
            for block in iter(lambda: source.read(1024 * 1024), b''):
                digest.update(block)
        files.append({'path': path.relative_to(root).as_posix(),
                      'bytes': path.stat().st_size, 'sha256': digest.hexdigest()})
    return {'schema_version': 1, 'file_count': len(files), 'files': files}


def load_manifest(path):
    """Read a manifest file written by this tool and check its basic shape."""
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except json.JSONDecodeError as error:
        raise ValueError(f'Manifest is not valid JSON: {error}')
    if not isinstance(data, dict) or data.get('schema_version') != 1 \
            or not isinstance(data.get('files'), list):
        raise ValueError('Manifest has an unsupported format')
    for row in data['files']:
        if not isinstance(row, dict) or not {'path', 'bytes', 'sha256'} <= set(row):
            raise ValueError('Manifest has an unsupported format')
    return data


def compare_manifests(old, new):
    """Compare two manifests and list added, removed, changed and unchanged paths."""
    before = {row['path']: row for row in old['files']}
    after = {row['path']: row for row in new['files']}
    added = sorted(set(after) - set(before))
    removed = sorted(set(before) - set(after))
    changed = sorted(p for p in set(before) & set(after)
                     if before[p]['sha256'] != after[p]['sha256'])
    unchanged = sorted(p for p in set(before) & set(after)
                       if before[p]['sha256'] == after[p]['sha256'])
    return {'added': added, 'removed': removed, 'changed': changed, 'unchanged': unchanged}


def format_size(count):
    size = float(count)
    for unit in ('B', 'KB', 'MB', 'GB'):
        if size < 1024 or unit == 'GB':
            return f'{int(size)} B' if unit == 'B' else f'{size:.1f} {unit}'
        size /= 1024


def format_report(manifest):
    """Return a short human-readable summary of a manifest."""
    files = manifest['files']
    total = sum(row['bytes'] for row in files)
    lines = [f"Files: {len(files)}", f"Total size: {format_size(total)}"]
    if files:
        counts = Counter(Path(row['path']).suffix.lower() for row in files)
        sizes = Counter()
        for row in files:
            sizes[Path(row['path']).suffix.lower()] += row['bytes']
        lines.append('')
        lines.append('By type:')
        for ext in sorted(counts):
            noun = 'file' if counts[ext] == 1 else 'files'
            lines.append(f"  {ext:<6} {counts[ext]:>4} {noun:<5} {format_size(sizes[ext]):>10}")
        largest = sorted(files, key=lambda r: (-r['bytes'], r['path']))[:3]
        lines.append('')
        lines.append('Largest:')
        for row in largest:
            lines.append(f"  {format_size(row['bytes']):>10}  {row['path']}")
    return '\n'.join(lines)


def format_diff(diff):
    lines = []
    for label, key in (('Added', 'added'), ('Removed', 'removed'), ('Changed', 'changed')):
        for path in diff[key]:
            lines.append(f'{label}: {path}')
    lines.append(f"{len(diff['unchanged'])} unchanged, {len(diff['added'])} added, "
                 f"{len(diff['removed'])} removed, {len(diff['changed'])} changed")
    return '\n'.join(lines)


def find_duplicates(manifest):
    """Group manifest files that share the same SHA-256 hash.

    Returns a list of sets, one per duplicated hash, each a dict with the
    hash, the file size, the sorted member paths and the bytes wasted by
    keeping the extra copies. Sets are ordered by wasted bytes, largest first.
    """
    by_hash = {}
    for row in manifest['files']:
        by_hash.setdefault(row['sha256'], []).append(row)
    groups = []
    for digest, rows in by_hash.items():
        if len(rows) < 2:
            continue
        size = rows[0]['bytes']
        paths = sorted(row['path'] for row in rows)
        groups.append({'sha256': digest, 'bytes': size, 'paths': paths,
                       'wasted': size * (len(paths) - 1)})
    groups.sort(key=lambda g: (-g['wasted'], g['paths']))
    return groups


def format_dupes(groups):
    """Return a human-readable summary of duplicate sets."""
    extra = sum(len(g['paths']) - 1 for g in groups)
    wasted = sum(g['wasted'] for g in groups)
    if not groups:
        return 'No duplicates found.'
    noun_set = 'set' if len(groups) == 1 else 'sets'
    noun_copy = 'copy' if extra == 1 else 'copies'
    lines = [f"{len(groups)} duplicate {noun_set}, {extra} extra {noun_copy}, "
             f"{format_size(wasted)} wasted by duplicates"]
    for g in groups:
        lines.append('')
        lines.append(f"  {g['sha256'][:12]}…  {format_size(g['bytes'])} each, "
                     f"{len(g['paths'])} copies")
        for path in g['paths']:
            lines.append(f"    {path}")
    return '\n'.join(lines)


def make_parser():
    parser = argparse.ArgumentParser(prog='media_manifest', description=__doc__.splitlines()[0])
    parser.add_argument('folder', type=Path, help='folder with media files')
    parser.add_argument('--ext', action='append', default=[], metavar='EXT',
                        help='extra extension to include, such as m4a or .flac (repeatable, comma list ok)')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--verify', type=Path, metavar='MANIFEST',
                      help='compare the folder with a saved manifest; exit 1 if anything differs')
    mode.add_argument('--report', action='store_true',
                      help='print a short human-readable summary instead of JSON')
    mode.add_argument('--dupes', action='store_true',
                      help='list files with identical content; exit 1 if any duplicates exist')
    parser.add_argument('--version', action='version', version=f'media_manifest {__version__}')
    return parser


def main(argv=None):
    parser = make_parser()
    args = parser.parse_args(argv)
    try:
        current = build_manifest(args.folder, normalize_extensions(args.ext))
        if args.verify:
            diff = compare_manifests(load_manifest(args.verify), current)
            print(format_diff(diff))
            return 0 if not (diff['added'] or diff['removed'] or diff['changed']) else 1
    except (ValueError, OSError) as error:
        parser.exit(2 if args.verify else 1, f'Cannot build manifest: {error}\n')
    if args.dupes:
        groups = find_duplicates(current)
        print(format_dupes(groups))
        return 1 if groups else 0
    if args.report:
        print(format_report(current))
    else:
        print(json.dumps(current, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
