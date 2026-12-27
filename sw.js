/* VIVID 비비드 — 홈 화면에 추가(PWA)용 최소 서비스 워커 (2026-12-27)
   - 설치 조건(Chrome beforeinstallprompt)만 충족하고, 데이터·상품 페이지는 캐시하지 않는다.
   - 신상·수정이 바로 보이도록 fetch 는 아무것도 가로채지 않고 네트워크로 그대로 보낸다. */
self.addEventListener('install', function(){ self.skipWaiting(); });
self.addEventListener('activate', function(event){ event.waitUntil(self.clients.claim()); });
self.addEventListener('fetch', function(){ /* pass-through: 캐시 없음 */ });
