"use client";
import { useEffect, useState } from "react";
import { isChunkError, recover } from "@/lib/chunk-recover";

// Ganti root layout: wajib <html>/<body>, style inline (CSS bisa gagal dimuat).
export default function GlobalError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  const chunk = isChunkError(error);
  const [stale, setStale] = useState(false);
  useEffect(() => {
    if (chunk && !recover(sessionStorage, () => window.location.reload())) setStale(true);
  }, [chunk]);
  const show = !chunk || stale;
  return (
    <html lang="en">
      <body style={{ fontFamily: "system-ui, sans-serif", margin: 0, minHeight: "100vh", display: "grid", placeItems: "center", textAlign: "center", padding: 24 }}>
        <div role="alert">
          {show ? (
            <>
              <h1 style={{ fontSize: 20 }}>{chunk ? "Versi baru tersedia" : "Terjadi kesalahan"}</h1>
              <p style={{ color: "#555" }}>{chunk ? "Versi baru tersedia, muat ulang halaman." : "Halaman gagal dimuat. Coba lagi."}</p>
              <button onClick={() => (chunk ? window.location.reload() : reset())} style={{ minHeight: 44, padding: "0 20px", borderRadius: 6, border: 0, background: "#111", color: "#fff", fontSize: 15 }}>
                {chunk ? "Muat ulang" : "Coba lagi"}
              </button>
            </>
          ) : (
            <p>Memuat…</p>
          )}
        </div>
      </body>
    </html>
  );
}
