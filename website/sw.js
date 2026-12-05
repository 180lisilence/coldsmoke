/* 雪迹 Cold Smoke 站点 Service Worker（P1-1 离线预缓存）。
 * 作用域：/coldsmoke/（本文件位于 /coldsmoke/sw.js）。
 * 策略：
 * - 安装时预缓存落地页、隐私页、选择页与两版游戏；
 * - 同源 GET 资源缓存优先，后台回源刷新（stale-while-revalidate）；
 * - 跨域第三方（GitHub API 更新记录）不走缓存，网络直连；
 * - 版本号升级时清理旧缓存。
 * 注意：Service Worker 仅在安全上下文（https 或 localhost）注册；
 * http 内网直连由页面注册脚本跳过，不影响在线游玩。
 */
var CACHE = 'coldsmoke-sw-v1';

var PRECACHE = [
  './official/',
  './official/index.html',
  './official/privacy.html',
  './play/',
  './play/index.html',
  './play/first.html',
  './play/second.html',
  './releases.json',
  './fonts/jost.css',
  './fonts/cormorant.css',
  './fonts/noto-serif-sc.css',
  './fonts/jost-0.woff2',
  './fonts/jost-1.woff2',
  './fonts/jost-2.woff2',
  './fonts/cormorant-0.woff2',
  './fonts/cormorant-1.woff2',
  './fonts/cormorant-2.woff2',
  './fonts/cormorant-3.woff2',
  './fonts/cormorant-4.woff2',
  './fonts/noto-serif-sc-0.woff2'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE)
      .then(function (cache) { return cache.addAll(PRECACHE); })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys()
      .then(function (keys) {
        return Promise.all(keys.filter(function (k) {
          return k.indexOf('coldsmoke-sw-') === 0 && k !== CACHE;
        }).map(function (k) { return caches.delete(k); }));
      })
      .then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  var req = event.request;
  if (req.method !== 'GET') return;
  var url = new URL(req.url);
  if (url.origin !== self.location.origin) return; // 第三方资源不缓存

  event.respondWith(
    caches.match(req).then(function (cached) {
      var network = fetch(req).then(function (resp) {
        if (resp && resp.ok) {
          var copy = resp.clone();
          caches.open(CACHE).then(function (cache) { cache.put(req, copy); });
        }
        return resp;
      }).catch(function () { return cached; });
      return cached || network;
    })
  );
});
