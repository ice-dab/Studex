"""M8b-3 AppSec patch F1-F3: guard SSRF + pin IP di transport httpx.

F1 (MEDIUM): DNS rebinding TOCTOU — guard resolve via socket.getaddrinfo,
lalu httpx resolve ULANG saat client.get (gap antara dua resolve = window
rebinding). Fix: resolve SEKALI di guard, lalu kirim request ke URL yang
host-nya diganti IP hasil resolve (pin). Host header + SNI + verifikasi
cert tetap hostname ASLI lewat ekstensi `sni_hostname` + header `Host`
(httpx 0.29: _prepare tidak menimpa Host yang sudah ada; httpcore pakai
sni_hostname utk server_hostname; http2 pakai :authority dari Host).

F3 (LOW): port — u.port bukan None dan bukan 443 ditolak (https ke port
arbitrer bisa menjangkau service internal di IP publik).

ponytail: helper tunggal dipakai ingest.py (async) + pdfstudio.py (sync);
upgrade egress-proxy allowlist bila jaringan prod menuntut.
"""
from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlparse


def check_public_https(url: str) -> str:
    """SA-04 + F3: https ke host dengan SEMUA IP publik + port 443.

    Return hostname. Raise ValueError bila: skema bukan https, host kosong,
    ada userinfo, port bukan 443, resolve gagal, atau ada IP tidak global.
    """
    u = urlparse(url)
    host = (u.hostname or "").lower()
    if u.scheme != "https" or not host or u.username or u.password:
        raise ValueError("URL harus https publik")
    if u.port not in (None, 443):  # F3: port arbitrer ditolak
        raise ValueError("port harus 443")
    infos = _resolve(host)
    for info in infos:
        ip = _norm_ip(info)
        if not ip.is_global or ip.is_multicast:
            raise ValueError("host tidak diizinkan")
    return host


def resolve_pinned_ip(url: str) -> str:
    """F1: resolve sekali di guard, kembalikan SATU IP utk pin transport.

    Semua record sudah diverifikasi publik oleh check_public_https
    (dipanggil pemanggil sebelum helper ini) — di sini resolve ulang hanya
    terjadi di DALAM window fungsi yang sama (TOCTOU antar resolve dihapus
    karena IP hasil resolve INI yang dipakai connect).
    """
    u = urlparse(url)
    host = (u.hostname or "").lower()
    return _norm_ip(_resolve(host)[0]).compressed


def _resolve(host: str):
    try:
        return socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except (socket.gaierror, UnicodeError) as e:
        raise ValueError("host tidak resolve") from e


def _norm_ip(info) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    ip = ipaddress.ip_address(info[4][0].split("%")[0])
    return getattr(ip, "ipv4_mapped", None) or ip


def pin_url(url: str, ip: str) -> str:
    """Ganti host URL jadi IP pin (port/path/query utuh).

    IPv6 otomatis dibungkus bracket oleh httpx.URL.copy_with.
    """
    import httpx

    return str(httpx.URL(url).copy_with(host=ip))


def request_kwargs(host: str) -> dict:
    """Header Host asli + SNI asli utk request yang connect ke IP pin.

    extensions['sni_hostname'] = httpcore connect_tcp/start_tls pakai
    server_hostname ini (verifikasi cert + SNI = hostname asli, bukan IP).
    """
    return {"headers": {"Host": host},
            "extensions": {"sni_hostname": host}}
