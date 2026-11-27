# Media Manifest

A small Python command-line tool for checking local media assets. It lists supported files, records their sizes and computes SHA-256 hashes in a repeatable JSON manifest.

## Run

Python 3.9 or later. No third-party packages or API keys.

```sh
python media_manifest.py ./media > manifest.json
python -m unittest discover -s tests -v
```

Supported extensions: MP4, MOV, WebM, MP3, WAV, PNG, JPG and JPEG. Files are sorted by relative path. Symlinked files are excluded. Nothing is uploaded, and source files are not changed.

## What this demonstrates

- Python command-line input and file handling
- Chunked hashing without loading whole videos into memory
- Deterministic JSON output
- Unit tests for empty folders, nested paths, ordering and symlink handling

This is a focused learning project developed with AI assistance and checked with automated tests. It is not a video decoder or a content-quality checker. A matching hash only confirms matching bytes. Do not publish manifests containing private filenames.
