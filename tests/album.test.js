'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const AlbumModel = require('../assets/js/models/album.js');

function album() {
  const model = new AlbumModel();
  const files = ['Đà Lạt #1.jpg', 'me.png', 'Đà Lạt #2.jpg'];
  model.load(files.map((file, i) => ({ file, thumb: i + '.webp' })), [files[2]]);
  return model;
}

test('search preserves original indices and matches Vietnamese names without accents', () => {
  const model = album();
  model.filter('  DA lat ', false);
  assert.deepEqual(model.visible, [0, 2]);
  assert.equal(model.adjacent(0, -1), 2);
  assert.equal(model.adjacent(2, 1), 0);
  assert.equal(decodeURIComponent(model.original(2)), '3d/Đà Lạt #2.jpg');
  assert.equal(new URL(model.original(2), 'file:///').hash, '');
});

test('removing the last visible favorite leaves no active photo', () => {
  const model = album();
  model.filter('lạt', true);
  assert.equal(model.selected, 2);
  model.toggleFavorite();
  model.filter('lạt', true);
  assert.deepEqual(model.visible, []);
  assert.equal(model.selected, -1);
  assert.equal(model.adjacent(-1, 1), -1);
  model.filter('', false);
  assert.equal(model.selected, 0);
});

test('invalid catalog entries leave the previous selection and file list intact', () => {
  const model = album();
  const previous = model.names;
  for (const bad of [null, {}, {file:'../a', thumb:'a'}, {file:'a', thumb:'..'}, {file:'.', thumb:'a'}]) {
    assert.equal(model.load([{file:'x', thumb:'a'}, bad]), false);
    assert.equal(model.names, previous);
    assert.equal(model.selected, 0);
  }
});

test('display copies never replace originals or accept an arbitrary path', () => {
  const model = new AlbumModel();
  const preview = 'view-0123456789abcdef01234567-0123456789abcdef.webp';
  const entry = {file: 'a #1.png', thumb: 'small.webp', width: 4000, height: 2200};
  model.load([{...entry, preview}]);
  assert.equal(model.display(0), '3d/thumbs/' + preview);
  assert.equal(model.original(0), '3d/a%20%231.png');
  assert.deepEqual(model.dimensions(0), {width: 4000, height: 2200});
  for (const invalid of [undefined, null, '../' + preview, 'https://example.org/view.webp']) {
    model.load([{...entry, preview: invalid, width: -2}]);
    assert.equal(model.display(0), model.original(0));
    assert.equal(model.dimensions(0), undefined);
  }
});

test('compact photo paths are constrained and fall back to the normal viewer', () => {
  const model = new AlbumModel();
  const name = 'compact-' + '1'.repeat(24) + '-' + 'b'.repeat(16) + '.webp';
  for (const compact of [name, undefined, null, '../' + name]) {
    model.load([{ file: 'a.jpg', thumb: 'a.webp', compact }]);
    assert.equal(model.compact(0), compact === name ? '3d/thumbs/' + name : '3d/a.jpg');
    assert.equal(model.original(0), '3d/a.jpg');
  }
});

test('clip items use the same ordering, search, favorites and encoded originals', () => {
  const model = new AlbumModel();
  const files = ['a.jpeg', 'Đà Lạt #1.MP4', 'test.WebM', 'a.mp4.png', 'a.webp'];
  model.load(files.map((file, i) => ({file, thumb: i + '.webp'})));
  assert.deepEqual(files.map((_, i) => model.isClip(i)), [false, true, true, false, false]);
  model.filter('da lat', false);
  assert.equal(model.selected, 1);
  model.toggleFavorite();
  model.filter('', true);
  assert.deepEqual(model.visible, [1]);
  assert.equal(model.original(1), '3d/' + encodeURIComponent(files[1]));
});
