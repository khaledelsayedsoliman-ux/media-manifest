# Changelog

## 1.0.0

- Added `--verify MANIFEST`: compares a folder with a saved manifest and lists added, removed and changed files. Exit code 0 when identical, 1 when different, 2 when the manifest cannot be read.
- Added `--report`: a short human-readable summary with file count, total size, a per-type table and the three largest files.
- Added `--ext`: include extra extensions such as `m4a` or `.flac`.
- Added `--version` and a `media-manifest` command when installed with pip.
- Manifest format unchanged (`schema_version` 1), so manifests from 0.x still verify.
- Tests grew from 6 to 22.

## 0.1

- First version: repeatable SHA-256 manifest of local media files, six unit tests.
