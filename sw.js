// Network only for data and authenticated app pages. Never cache signals.
self.addEventListener('install',e=>{self.skipWaiting()});
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{if(e.request.mode==='navigate' && new URL(e.request.url).origin===self.location.origin){e.respondWith(fetch(e.request).catch(()=>new Response('<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><body style="background:#080b13;color:#f5d278;font:20px system-ui;padding:24px"><h1>BOT TRADER AI VIP • OFFLINE</h1><p>Không có kết nối. Không có tín hiệu hiện hành.</p><a style="color:white" href="/">Thử lại</a></body></html>',{headers:{'Content-Type':'text/html; charset=utf-8'}})))}});
