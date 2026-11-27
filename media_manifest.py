"""Build a deterministic SHA-256 manifest of local media files. No network calls."""
import argparse
import hashlib
import json
from pathlib import Path

MEDIA_EXTENSIONS = {'.mp4', '.mov', '.webm', '.mp3', '.wav', '.png', '.jpg', '.jpeg'}

def build_manifest(root: Path) -> dict:
    root = Path(root).resolve()
    if not root.is_dir():
        raise ValueError('Input must be an existing directory')
    files = []
    for path in sorted(root.rglob('*')):
        # Do not follow symlinks or include files outside the selected folder.
        if path.is_symlink() or not path.is_file() or path.suffix.lower() not in MEDIA_EXTENSIONS:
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

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    args = parser.parse_args()
    try:
        result = build_manifest(args.folder)
    except (ValueError, OSError) as error:
        parser.exit(1, f'Cannot build manifest: {error}\n')
    print(json.dumps(result, indent=2))

if __name__ == '__main__':
    main()
