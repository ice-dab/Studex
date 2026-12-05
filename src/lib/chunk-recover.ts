// Pemulihan ChunkLoadError (deploy transien: HTML lama menunjuk chunk build lain).
export const KEY = "studex-chunk-reload";
export const WINDOW_MS = 30_000;

export function isChunkError(e: unknown): boolean {
  const x = e as { name?: string; message?: string } | string | null | undefined;
  const s = typeof x === "string" ? x : `${x?.name ?? ""} ${x?.message ?? ""}`;
  return RE.test(s);
}

type Store = Pick<Storage, "getItem" | "setItem">;

/** true = reload dilakukan (sekali); false = sudah reload <30 dtk lalu, tampilkan pesan. */
export function recover(store: Store, reload: () => void, now = Date.now()): boolean {
  let last = 0;
  try { last = Number(store.getItem(KEY)) || 0; } catch {}
  if (last && now - last < WINDOW_MS) return false;
  try { store.setItem(KEY, String(now)); } catch { return false; } // tanpa storage = cegah loop
  reload();
  return true;
}

const RE = /ChunkLoadError|Loading chunk [\w-]+ failed|Loading CSS chunk|Failed to fetch dynamically imported module|error loading dynamically imported module|Importing a module script failed/i;

/** Inline <head> script: jalan sebelum hydration (chunk hilang = React tak pernah mount).
 *  Juga tangkap <script src=/_next/static/> yang gagal (error resource tak bubble: pakai capture). */
export const INLINE_SCRIPT = `(function(){
var K=${JSON.stringify(KEY)},W=${WINDOW_MS},RE=new RegExp(${JSON.stringify(RE.source)},"i");
function banner(){if(document.getElementById("chunk-stale"))return;
var d=document.createElement("div");d.id="chunk-stale";d.setAttribute("role","alert");
d.style.cssText="position:fixed;left:0;right:0;bottom:0;z-index:2147483647;display:flex;flex-wrap:wrap;gap:12px;align-items:center;justify-content:center;padding:16px;background:#111;color:#fff;font:14px system-ui,sans-serif";
d.innerHTML="<span>Versi baru tersedia, muat ulang.</span>";
var b=document.createElement("button");b.textContent="Muat ulang";
b.style.cssText="min-height:44px;padding:0 16px;border:0;border-radius:6px;background:#fff;color:#111;font:inherit";
b.onclick=function(){location.reload()};d.appendChild(b);(document.body||document.documentElement).appendChild(d)}
function go(){var l=0,n=Date.now();try{l=+sessionStorage.getItem(K)||0}catch(e){}
if(l&&n-l<W)return banner();
try{sessionStorage.setItem(K,String(n))}catch(e){return banner()}
location.reload()}
function chk(x){var s=typeof x==="string"?x:(x&&((x.name||"")+" "+(x.message||"")))||"";if(RE.test(s))go()}
window.addEventListener("error",function(e){var t=e.target;
if(t&&t.tagName==="SCRIPT"&&/\\/_next\\/static\\//.test(t.src||""))return go();
chk(e.error||e.message)},true);
window.addEventListener("unhandledrejection",function(e){chk(e.reason)});
})();`;
