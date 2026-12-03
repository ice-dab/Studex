"""W19 A5 uji sensitivitas: tes (2) harus GAGAL bila kode di-patch agar
verified lolos saat layanan down (semua timeout). Dijalankan manual; hasil
dicatat di backend-report.md §6. NOL jaringan nyata (MockTransport timeout).

Pemakaian:
  python sens_w19.py --phase baseline   # kode produksi normal -> tes hijau
  python sens_w19.py --phase broken     # patch sementara -> tes (2) GAGAL
"""
import asyncio
import os
import sys

os.environ.setdefault("STUDX_AUTOPILOT_DISABLED", "1")
os.environ.pop("ILMU_API_KEY", None)

import httpx  # noqa: E402

import app.autopilot_stages as st  # noqa: E402


def timeout_transport():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("simulated: service down")

    return httpx.MockTransport(handler)


TEST = "(2) all-timeout -> status uncertain, NOT verified"


async def run_check(broken: bool) -> tuple[bool, str]:
    st._TRANSPORT_OVERRIDE = timeout_transport()
    try:
        if broken:
            # PATCH SEMENTARA (disengaja): layanan down dianggap verified
            orig = st._classify_per_source

            def broken_classify(crossref, openalex, doi,
                                deadline_exceeded=False):
                return {"status": "verified", "title": None}

            st._classify_per_source = broken_classify
            try:
                res = await st._verify_doi("10.1000/anything")
            finally:
                st._classify_per_source = orig
        else:
            res = await st._verify_doi("10.1000/anything")
    finally:
        st._TRANSPORT_OVERRIDE = None
    if res["status"] == "uncertain":
        return True, f"PASS: {TEST} -> uncertain"
    return False, f"FAIL: {TEST} -> {res['status']!r} (bukan uncertain)"


def main() -> int:
    broken = "--phase" in sys.argv and "broken" in sys.argv[sys.argv.index(
        "--phase") + 1:sys.argv.index("--phase") + 2]
    ok, msg = asyncio.run(run_check(broken))
    print(("broken=" if broken else "baseline=") + msg)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
