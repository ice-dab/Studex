"use client";
import { useEffect, useState } from "react";
import { isChunkError, recover } from "@/lib/chunk-recover";

export default function Error({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  const chunk = isChunkError(error);
  const [stale, setStale] = useState(false);
  useEffect(() => {
    if (chunk && !recover(sessionStorage, () => window.location.reload())) setStale(true);
  }, [chunk]);
  const show = !chunk || stale; // saat reload sekali berjalan, jangan kedip pesan
  return (
    <div role="alert" className="mx-auto flex min-h-[60vh] max-w-md flex-col items-center justify-center gap-4 p-6 text-center">
      {show && (
        <>
          <h1 className="text-xl font-semibold">{chunk ? "Versi baru tersedia" : "Terjadi kesalahan"}</h1>
          <p className="text-sm text-ink/70">{chunk ? "Versi baru tersedia, muat ulang halaman." : "Halaman gagal dimuat. Coba lagi."}</p>
          <button onClick={() => (chunk ? window.location.reload() : reset())} className="min-h-[44px] rounded-md bg-ink px-5 font-medium text-white">
            {chunk ? "Muat ulang" : "Coba lagi"}
          </button>
        </>
      )}
    </div>
  );
}
