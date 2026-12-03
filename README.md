# Media Manifest

A small Python command-line tool for checking local media assets. It lists supported files, records their sizes and computes SHA-256 hashes in a repeatable JSON manifest.

Use it to confirm that a folder of clips, voice-overs and images is exactly the same before and after you copy, upload or hand it off.

## Run

Python 3.9 or later. No third-party packages or API keys.

```sh
python media_manifest.py ./media > manifest.json
python -m unittest discover -s tests -v
```

## Example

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

Run it again later and compare the two manifests with any diff tool. A changed hash means the file changed.

## Behavior

- Supported extensions: MP4, MOV, WebM, MP3, WAV, PNG, JPG and JPEG.
- Files are sorted by relative path, so the same folder always gives the same output.
- Symlinked files are excluded. Nothing is uploaded, and source files are not changed.
- Large videos are hashed in chunks and never loaded into memory whole.
- Exit code 1 and a short message if the folder does not exist.

## Tests

Six unit tests cover empty folders, nested paths, ordering and symlink handling.

## Limits

This is a focused learning project developed with AI assistance and checked with automated tests. It is not a video decoder or a content-quality checker. A matching hash only confirms matching bytes. Do not publish manifests containing private filenames.

## Ideas for next

- A `--verify manifest.json` mode that reports added, removed and changed files.
- Optional extra extensions through a flag.
- A short report mode for humans.

## License

MIT, see [LICENSE](LICENSE).
