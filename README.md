# Media Manifest

A small Python command-line tool for local media folders. It records file sizes and SHA-256 hashes in a repeatable JSON manifest, then tells you later whether anything was added, removed or changed.

Use it to confirm that a folder of clips, voice-overs and images is exactly the same before and after you copy, upload or hand it off.

No third-party packages, no network calls, and your files are never modified. Python 3.9 or later.

## Quick start

```sh
python media_manifest.py ./media > manifest.json      # build a manifest
python media_manifest.py ./media --verify manifest.json   # check it later
python media_manifest.py ./media --report             # human-readable summary
python media_manifest.py ./media --dupes              # list identical files (exit 1 if any)
python -m unittest discover -s tests -v               # run the tests
```

Or install the command: `pip install .` then use `media-manifest ./media`.

## Build a manifest

For a folder with `clips/intro.mp4` and `voice.wav`:

```json
{
  "schema_version": 1,
  "file_count": 2,
  "files": [
    {
      "path": "clips/intro.mp4",
      "bytes": 5,
      "sha256": "c432b372e0e30267e65e26a12a42c7957ab52e25dfe3c6d4b929213d88965e45"
    },
    {
      "path": "voice.wav",
      "bytes": 5,
      "sha256": "c57d7e92019708b614c90fa3685cd644f543a60153fb99ec9b67c381a245fb2a"
    }
  ]
}
```

## Verify a folder

```sh
$ python media_manifest.py ./media --verify manifest.json
Added: new.jpg
Removed: cover.png
Changed: voice.wav
1 unchanged, 1 added, 1 removed, 1 changed
```

Exit code is 0 when the folder matches, 1 when it differs and 2 when the manifest cannot be read. That makes it easy to use in a script.

## Report

```sh
$ python media_manifest.py ./media --report
Files: 3
Total size: 3.8 KB

By type:
  .mp4      1 file      2.9 KB
  .png      1 file       120 B
  .wav      1 file       800 B

Largest:
      2.9 KB  clips/intro.mp4
       800 B  voice.wav
       120 B  cover.png
```

## Options

| Option | What it does |
| --- | --- |
| `--verify MANIFEST` | Compare the folder with a saved manifest |
| `--report` | Print a short summary instead of JSON |
| `--ext EXT` | Include extra extensions, such as `--ext m4a,flac` (repeatable) |
| `--version` | Print the version |

Default extensions: MP4, MOV, WebM, MP3, WAV, PNG, JPG and JPEG. Files are sorted by relative path, so the same folder always gives the same output. Symlinked files are excluded. Large videos are hashed in chunks and never loaded into memory whole.

## Tests

22 unit tests cover empty folders, nested paths, ordering, symlinks, extra extensions, manifest loading and validation, the verify result for every kind of change, the report output and the command-line exit codes.

## Limits

This is a focused project developed with AI assistance and checked with automated tests. It is not a video decoder or a content-quality checker. A matching hash only confirms matching bytes. Do not publish manifests containing private filenames.

## Roadmap

- Ignore patterns, for example `--exclude "*.tmp"`.
- Write the manifest to a file with `--output`.
- A faster mode that skips hashing files whose size and modified time are unchanged.

See [CHANGELOG.md](CHANGELOG.md) for what changed in each version.

## License

MIT, see [LICENSE](LICENSE).
