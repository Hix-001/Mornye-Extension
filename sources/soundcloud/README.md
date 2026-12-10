# SoundCloud

Version `1.0.18` metadata and download provider for Mornye (`minAppVersion: 4.9.1`).

## Features

- **Home Feed**: Loads SoundCloud Discover shelves via `mixed-selections?variant=everyone` (curated playlists and genre `system-playlist` collections).
- **Search & Metadata**: Supports tracks, albums, artists (with paginated album cursors), playlists, `soundcloud:system-playlists:*` URNs, and related tracks.
- **URL Resolution**: Resolves `soundcloud.com`, `m.soundcloud.com`, short `on.soundcloud.com` redirects, and `soundcloud.com/discover/sets/...` system playlist links.
- **Artwork**: Uses `-t500x500` artwork on playlists, albums, and curated collections (including `calculated_artwork_url` on system playlists) where `-original` assets return `404`.
- **Downloads & Health**: Reports lossy quality `aac_160` (`kind: "lossy"`, saved as M4A without re-encoding via segmented HLS or progressive fallback) and checks `HEAD https://soundcloud.com/` for service health.

## Validation

```sh
node --test tests/soundcloud_*.test.cjs
python3 scripts/build_packages.py soundcloud
python3 scripts/build_packages.py soundcloud --check
```
