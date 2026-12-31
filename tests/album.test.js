'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const AlbumModel = require('../js/models/album.js');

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
