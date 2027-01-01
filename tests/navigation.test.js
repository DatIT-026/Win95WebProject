const { test } = require('node:test');
const assert = require('node:assert/strict');
const {
  destination,
  searchFor,
  canPreview,
  Navigation,
  HOME,
  addressFor,
} = require('../app/browser/models/navigation.js');
const { fitPosition, fitSize } = require('../assets/js/models/geometry.js');

const valid = new Map([
  ['  example.com ', 'https://example.com/'],
  ['//example.com/a?q=x#c', 'https://example.com/a?q=x#c'],
  ['HTTPS://EXAMPLE.com/hello world', 'https://example.com/hello%20world'],
  ['http://example.net:8000', 'http://example.net:8000/'],
  ['localhost:8080', 'https://localhost:8080/'],
  ['demo.test:444/ab', 'https://demo.test:444/ab'],
  ['[::1]:8000', 'https://[::1]:8000/'],
  ['127.0.0.1', 'https://127.0.0.1/'],
  ['bücher.de', 'https://xn--bcher-kva.de/'],
]);
for (const [text, url] of valid) {
  test('canonical address ' + text, () =>
    assert.deepEqual(destination(text), { kind: 'website', url }),
  );
}

for (const text of [
  '',
  '   ',
  'https://',
  'http:/wrong',
  'file:///tmp',
  'data:text/plain,hello',
  'javascript:void(0)',
  'HTTPS:////example.test',
  'https://demo:90000',
  'user@example.com',
  'https://user:pw@example.com',
  'https://no host/',
  '//',
  '/relative',
  'https://a..b',
  'https://example.com\\test',
  'https://exa\nmple.net',
  'https://.test',
]) {
  test('reject ' + JSON.stringify(text), () => assert.throws(() => destination(text)));
}

test('the Lucky address is a display alias for one HTTPS page', () => {
  const target = 'https://datit-026.github.io/thu-khoa-ly-mobile-version/';
  const alias = 'http://thu-khoa-ly/';
  const page = destination(target);
  assert.equal(addressFor(page), alias);
  assert.equal(destination(alias).url, target);
  assert.equal(destination('http://thu-khoa-ly'), page);
  assert.equal(canPreview(page, 'null'), true);
  for (const other of [alias + 'help', target + '?other', 'https://thu-khoa-ly.example/']) {
    assert.equal(addressFor(destination(other)), other);
  }
});

test('search queries are encoded as one parameter', () => {
  const text = 'mùa hè & #1 + BA';
  assert.deepEqual([...new URL(destination(text).url).searchParams], [['q', text]]);
  assert.equal(searchFor('github.com').kind, 'search');
  assert.throws(() => searchFor('  '));
});

test('allow preview only for third party HTTPS', () => {
  const origin = 'https://my.test';
  assert.equal(canPreview(HOME, origin), false);
  assert.equal(canPreview(searchFor('test'), origin), false);
  assert.equal(canPreview(destination('my.test/index.html'), origin), false);
  assert.equal(canPreview(destination('http://other.test'), origin), false);
  assert.equal(canPreview(destination('other.test'), origin), true);
});

test('local history boundaries, duplicate visit, Home and branch', () => {
  const nav = new Navigation();
  const a = destination('a.test'),
    b = destination('b.test');
  nav.back();
  assert.equal(nav.current, HOME);
  nav.visit(a);
  nav.visit(a);
  nav.visit(b);
  nav.back();
  assert.equal(nav.current, a);
  nav.back();
  assert.equal(nav.current, HOME);
  nav.forward();
  assert.equal(nav.current, a);
  nav.visit(HOME);
  assert.equal(nav.canGoForward, false);
  nav.forward();
  assert.equal(nav.current, HOME);
  nav.back();
  assert.equal(nav.current, a);
});

test('keeps the last 100 entries', () => {
  const nav = new Navigation();
  for (let i = 0; i < 120; i++) nav.visit(destination('site' + i + '.test'));
  for (let i = 0; i < 120; i++) nav.back();
  assert.equal(nav.current.url, 'https://site20.test/');
});

test('a window stays in its work area on every edge', () => {
  const area = { width: 1000, height: 700 };
  assert.deepEqual(fitPosition(-20, -20, 400, 300, area), { left: 0, top: 0 });
  assert.deepEqual(fitPosition(800, 590, 400, 300, area), { left: 600, top: 400 });
  assert.deepEqual(fitPosition(25, 95, 400, 300, area), { left: 25, top: 95 });
  assert.deepEqual(fitPosition(90, 55, 1200, 900, area), { left: 0, top: 0 });
});

test('resizing observes minimum size and available space', () => {
  const area = { width: 1000, height: 700 };
  assert.deepEqual(fitSize(400, 300, 900, 900, area), { width: 600, height: 400 });
  assert.deepEqual(fitSize(100, 100, 0, 0, area), { width: 300, height: 210 });
});
test('sibling web projects can preview without nesting this desktop', () => {
  const origin = 'https://datit-026.github.io';
  const path = '/Win95WebProject/';
  assert.equal(canPreview(destination(origin + '/Train-Ride/'), origin, path), true);
  assert.equal(canPreview(destination(origin + path), origin, path), false);
  assert.equal(canPreview(destination(origin + '/Win95WebProject'), origin, path), false);
  assert.equal(canPreview(destination(origin + path + 'app/browser/'), origin, path), false);
});

test('ambiguous input has an explicit fallback', () => {
  assert.throws(() => destination('app/radio'));
  assert.throws(() => destination('h ttps://bad.example'));
  assert.equal(destination('Business Analyst').kind, 'search');
  assert.equal(destination('how to use github.com').kind, 'search');
  assert.equal(
    destination('example.com/page?q=http://a.test').url,
    'https://example.com/page?q=http://a.test',
  );
});

test('fractional pointer coordinates restore to the same CSS pixel', () => {
  const area = { width: 1280, height: 758 };
  const size = fitSize(0, 0, 379.5, 285.2, area);
  const pos = fitPosition(639.2, 337.5, size.width, size.height, area);
  assert.deepEqual(size, { width: 380, height: 285 });
  assert.deepEqual(pos, { left: 639, top: 338 });
  assert.deepEqual(fitPosition(pos.left, pos.top, size.width, size.height, area), pos);
});

test('the classic address names only the local home page', () => {
  assert.equal(HOME.url, 'http://www.google.com/');
  assert.equal(destination(HOME.url), HOME);
  assert.equal(destination('HTTP://WWW.GOOGLE.COM:80'), HOME);
  assert.equal(destination('http://www.google.com/search?q=test').kind, 'website');
  assert.equal(destination('https://www.google.com/').kind, 'website');
});
