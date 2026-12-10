const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const sourcePath = path.join(__dirname, '../sources/soundcloud/index.js');
const manifestPath = path.join(__dirname, '../sources/soundcloud/manifest.json');
const bundledIconPath = path.join(__dirname, '../sources/soundcloud/icon.png');
const storeIconPath = path.join(__dirname, '../icons/soundcloud.png');

const source = fs.readFileSync(sourcePath, 'utf8');
const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf8'));
const json = body => ({ statusCode: 200, ok: true, body: JSON.stringify(body) });

function runtime(get, { cached = true } = {}) {
  const calls = [];
  let registered;
  const context = vm.createContext({
    registerExtension(value) { registered = value; },
    log: { info() {}, debug() {}, warn() {}, error() {} },
    storage: { get() {}, set() {} },
    utils: { randomUserAgent: () => 'Test', sleep: () => true },
    matching: { compareStrings: () => 1, compareDuration: () => 1 },
    http: {
      get(url, headers) {
        const parsed = new URL(url);
        calls.push(parsed);
        return get(parsed, headers, calls.length);
      },
    },
  });
  vm.runInContext(source, context);
  if (cached) {
    context.state.clientId = 'c'.repeat(32);
    context.state.clientIdExpiry = Date.now() + 60000;
  }
  return { context, calls, registered };
}

test('manifest configures lossy quality kind, home feed, HEAD health check, and matching PNG icons', () => {
  assert.equal(manifest.version, '1.0.18');
  assert.equal(manifest.icon, 'icon.png');
  assert.equal(manifest.qualityOptions[0].id, 'aac_160');
  assert.equal(manifest.qualityOptions[0].kind, 'lossy');
  assert.equal(manifest.capabilities.homeFeed, true);
  assert.deepEqual(manifest.serviceHealth, [{
    id: 'soundcloud',
    label: 'SoundCloud',
    url: 'https://soundcloud.com/',
    method: 'HEAD',
    timeoutMs: 5000,
    cacheTtlSeconds: 60,
    required: true,
  }]);

  const bundledIcon = fs.readFileSync(bundledIconPath);
  const storeIcon = fs.readFileSync(storeIconPath);
  assert.equal(bundledIcon.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a])), true);
  assert.equal(bundledIcon.equals(storeIcon), true);
});

test('getHomeFeed maps curated playlists and system-playlists with t500x500 artwork', () => {
  const { registered, calls } = runtime(url => {
    assert.equal(url.pathname, '/mixed-selections');
    assert.equal(url.searchParams.get('variant'), 'everyone');
    return json({
      collection: [
        {
          id: 'soundcloud:selections:buzzing',
          urn: 'soundcloud:selections:buzzing',
          title: 'Artists to watch out for',
          items: {
            collection: [
              {
                kind: 'playlist',
                id: 1988906940,
                title: 'Buzzing Mexico',
                description: 'Fresh picks',
                artwork_url: 'https://i1.sndcdn.com/artworks-abc-large.jpg',
                permalink_url: 'https://soundcloud.com/buzzing-playlists/sets/buzzing-mexico',
                is_album: false,
                set_type: '',
                user: { id: 1, username: 'New!' },
              },
            ],
          },
        },
        {
          id: 'soundcloud:selections:trending-by-genre-playlists',
          urn: 'soundcloud:selections:trending-by-genre-playlists',
          title: 'Trending by genre',
          items: {
            collection: [
              {
                kind: 'system-playlist',
                id: 'soundcloud:system-playlists:trending-by-genre:trap',
                title: 'Trap',
                short_title: 'Trap',
                short_description: 'Top trap hits',
                artwork_url: null,
                calculated_artwork_url: 'https://i1.sndcdn.com/artworks-sys-large.jpg',
                permalink_url: 'https://soundcloud.com/discover/sets/trending-by-genre:trap',
                user: { id: 193, username: 'SoundCloud' },
              },
            ],
          },
        },
      ],
    });
  });

  const feed = registered.getHomeFeed();
  assert.equal(calls.length, 1);
  assert.equal(feed.success, true);
  assert.equal(feed.sections.length, 2);

  assert.equal(feed.sections[0].title, 'Artists to watch out for');
  assert.equal(feed.sections[0].items[0].id, '1988906940');
  assert.equal(feed.sections[0].items[0].type, 'playlist');
  assert.equal(feed.sections[0].items[0].cover_url, 'https://i1.sndcdn.com/artworks-abc-t500x500.jpg');
  assert.equal(feed.sections[0].items[0].description, 'Fresh picks');
  assert.equal(feed.sections[0].items[0].provider_id, 'soundcloud');

  assert.equal(feed.sections[1].title, 'Trending by genre');
  assert.equal(feed.sections[1].items[0].id, 'soundcloud:system-playlists:trending-by-genre:trap');
  assert.equal(feed.sections[1].items[0].type, 'playlist');
  assert.equal(feed.sections[1].items[0].cover_url, 'https://i1.sndcdn.com/artworks-sys-t500x500.jpg');
  assert.equal(feed.sections[1].items[0].description, 'Top trap hits');
});

test('getHomeFeed handles failures without throwing', () => {
  const { registered } = runtime(() => ({ statusCode: 503, ok: false, body: '' }));
  const feed = registered.getHomeFeed();
  assert.equal(feed.success, false);
  assert.match(feed.error, /HTTP 503/);
  assert.deepEqual(Array.from(feed.sections), []);
});

test('getPlaylist fetches system-playlist URNs and preserves mixed track order', () => {
  const urn = 'soundcloud:system-playlists:trending-by-genre:trap';
  const { registered, calls } = runtime(url => {
    if (url.pathname === '/system-playlists/' + encodeURIComponent(urn)) {
      return json({
        kind: 'system-playlist',
        id: urn,
        short_title: 'Trap',
        short_description: 'Charting Trap',
        artwork_url: null,
        calculated_artwork_url: 'https://i1.sndcdn.com/artworks-trap-large.jpg',
        user: { id: 193, username: 'SoundCloud' },
        tracks: [
          { id: 101, title: 'Track 1', duration: 120000, user: { username: 'Artist 1' } },
          { id: 102 },
          { id: 103, title: 'Track 3', duration: 150000, user: { username: 'Artist 3' } },
        ],
      });
    }
    if (url.pathname === '/tracks') {
      assert.equal(url.searchParams.get('ids'), '102');
      return json([
        { id: 102, title: 'Track 2', duration: 140000, user: { username: 'Artist 2' } },
      ]);
    }
    return { statusCode: 404, ok: false, body: '{}' };
  });

  const pl = registered.getPlaylist(urn);
  assert.equal(calls.length, 2);
  assert.equal(pl.id, urn);
  assert.equal(pl.name, 'Trap');
  assert.equal(pl.description, 'Charting Trap');
  assert.equal(pl.cover_url, 'https://i1.sndcdn.com/artworks-trap-t500x500.jpg');
  assert.deepEqual(Array.from(pl.tracks, t => [t.id, t.track_number]), [
    ['101', 1],
    ['102', 2],
    ['103', 3],
  ]);
});

test('handleUrl resolves SoundCloud Discover system-playlist links without duplicate playlist fetches', () => {
  const urn = 'soundcloud:system-playlists:trending-by-genre:trap';
  const { registered, calls } = runtime(url => {
    if (url.pathname === '/resolve') {
      return json({
        kind: 'system-playlist',
        id: urn,
        title: 'Trap',
        short_description: 'Trending Trap',
        calculated_artwork_url: 'https://i1.sndcdn.com/artworks-trap-large.jpg',
        user: { id: 193, username: 'SoundCloud' },
        tracks: [
          { id: 201 },
        ],
      });
    }
    if (url.pathname === '/tracks') {
      return json([
        { id: 201, title: 'Track 201', duration: 180000, user: { username: 'Artist 201' } },
      ]);
    }
    return { statusCode: 404, ok: false, body: '{}' };
  });

  const res = registered.handleUrl('https://soundcloud.com/discover/sets/trending-by-genre:trap');
  assert.equal(calls.length, 2);
  assert.equal(res.success, true);
  assert.equal(res.type, 'playlist');
  assert.equal(res.id, urn);
  assert.equal(res.name, 'Trap');
  assert.equal(res.description, 'Trending Trap');
  assert.equal(res.cover_url, 'https://i1.sndcdn.com/artworks-trap-t500x500.jpg');
  assert.equal(res.tracks.length, 1);
  assert.equal(res.tracks[0].id, '201');
});
