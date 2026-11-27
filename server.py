"""Yargıtay Karar Arama MCP sunucusu (karararama.yargitay.gov.tr, yeni arayüz API'si).

Araçlar: yargitay_karar_ara, yargitay_karar_metni, yargitay_daire_listesi.
Siteye sade, kimlik taklidi içermeyen istekler atar; istekler arasında bekler.
Çalıştırma: MCP_TRANSPORT=stdio python server.py
"""
from __future__ import annotations

import asyncio
import html
import os
import re
import time
from typing import Optional

import httpx
from fastmcp import FastMCP

BASE = "https://karararama-services.yargitay.gov.tr"
HEADERS = {"Accept": "application/json", "User-Agent": "yargitay-mcp/2.0 (kisisel hukuki arastirma)"}
MIN_INTERVAL = float(os.environ.get("YARGITAY_MIN_INTERVAL", "2"))

mcp = FastMCP("Yargıtay Karar Arama")

_lock = asyncio.Lock()
_last = 0.0
_daireler: Optional[list[dict]] = None


async def _get(path: str, params: dict | None = None):
    global _last
    async with _lock:
        wait = MIN_INTERVAL - (time.monotonic() - _last)
        if wait > 0:
            await asyncio.sleep(wait)
        async with httpx.AsyncClient(base_url=BASE, headers=HEADERS, timeout=60) as c:
            r = await c.get(path, params=params)
            if r.status_code == 429:
                await asyncio.sleep(20)
                r = await c.get(path, params=params)
        _last = time.monotonic()
    if r.status_code == 429:
        raise RuntimeError("Site hız sınırına takıldı; 1-2 dakika bekleyip tekrar deneyin.")
    if r.status_code == 400:
        try:
            raise ValueError(r.json().get("message", r.text))
        except ValueError:
            raise
        except Exception:
            raise ValueError(r.text[:300])
    r.raise_for_status()
    return r.json()


async def _daire_listesi() -> list[dict]:
    global _daireler
    if _daireler is None:
        _daireler = await _get("/api/daireler/all")
    return _daireler


def _tr(s: str) -> str:
    return s.replace("İ", "i").replace("I", "ı").lower().replace("i̇", "i")


def _temiz(s: str) -> str:
    s = re.sub(r"<em>(.*?)</em>", r"\1", s or "")
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def _tarih(v: Optional[str]) -> Optional[str]:
    """GG.AA.YYYY -> YYYY-MM-DD."""
    if not v:
        return None
    m = re.fullmatch(r"(\d{2})\.(\d{2})\.(\d{4})", v)
    if not m:
        raise ValueError("Tarih GG.AA.YYYY biçiminde olmalıdır (örn. 01.01.2024).")
    return f"{m.group(3)}-{m.group(2)}-{m.group(1)}"


@mcp.tool
async def yargitay_daire_listesi() -> list[str]:
    """Aramada kullanılabilecek daire/kurul adlarını listeler."""
    return [d["title"] for d in sorted(await _daire_listesi(), key=lambda d: d.get("sirano", 0))]


@mcp.tool
async def yargitay_karar_ara(
    aranan: str,
    daire: Optional[str] = None,
    esas_yil_min: Optional[int] = None,
    esas_yil_max: Optional[int] = None,
    karar_yil_min: Optional[int] = None,
    karar_yil_max: Optional[int] = None,
    baslangic_tarihi: Optional[str] = None,
    bitis_tarihi: Optional[str] = None,
    sayfa: int = 1,
    sayfa_boyutu: int = 10,
) -> dict:
    """Yargıtay (ve bölge adliye) kararlarında arama yapar.

    aranan: en az 3 karakter; kesin ifade için çift tırnak kullanın: "haksız fesih".
    daire: tam ad (örn. "9. Hukuk Dairesi"); adlar için yargitay_daire_listesi.
    Tarihler GG.AA.YYYY. sayfa 1'den başlar. Sonuçtaki id ile yargitay_karar_metni çağrılır.
    """
    params: dict = {"searchText": aranan, "page": max(sayfa, 1) - 1, "size": min(max(sayfa_boyutu, 1), 50)}
    if daire:
        eslesen = [d for d in await _daire_listesi() if _tr(d["title"]) == _tr(daire.strip())]
        if not eslesen:
            raise ValueError(f"Daire bulunamadı: {daire}. yargitay_daire_listesi ile geçerli adlara bakın.")
        params["daireIds"] = [d["id"] for d in eslesen]
    for k, v in (("esasYilMin", esas_yil_min), ("esasYilMax", esas_yil_max),
                 ("kararYilMin", karar_yil_min), ("kararYilMax", karar_yil_max),
                 ("kararTarihiMin", _tarih(baslangic_tarihi)), ("kararTarihiMax", _tarih(bitis_tarihi))):
        if v is not None:
            params[k] = v
    d = await _get("/api/kararlar", params)
    sonuc = []
    for k in d.get("content", []):
        sonuc.append({
            "id": k["id"],
            "mahkeme": k.get("mahkemeAdi"),
            "daire": k.get("daireAdi"),
            "esas_no": f"{k.get('dosyaYil')}/{k.get('dosyaSira')}",
            "karar_no": f"{k.get('kararYil')}/{k.get('kararSira')}",
            "karar_tarihi": k.get("kararTarihi"),
            "sonuc": k.get("ustKararTuruTitle"),
            "dava_turu": k.get("davaTuruTitle"),
            "ozet": _temiz(k.get("snippet", "")),
        })
    return {
        "toplam": d.get("totalElements"),
        "sayfa": (d.get("number") or 0) + 1,
        "sayfa_boyutu": d.get("size"),
        "sonuclar": sonuc,
    }


@mcp.tool
async def yargitay_karar_metni(id: str) -> dict:
    """Arama sonucundaki id ile kararın tam metnini düz metin olarak getirir."""
    k = await _get(f"/api/kararlar/karar/{id}")
    metin = re.sub(r"<br\s*/?>|</(p|li|div)>", "\n", k.get("kvtcontent", ""), flags=re.I)
    metin = html.unescape(re.sub(r"<[^>]+>", "", metin)).replace("\xa0", " ")
    metin = re.sub(r"[ \t]+", " ", metin)
    metin = re.sub(r"\n\s*\n+", "\n\n", metin).strip()
    return {
        "mahkeme": k.get("mahkemeAdi"),
        "esas_no": f"{k.get('dosyaYil')}/{k.get('dosyaSira')}",
        "karar_no": f"{k.get('kararYil')}/{k.get('kararSira')}",
        "karar_tarihi": k.get("kararTarihi"),
        "sonuc": k.get("ustKararTuruTitle"),
        "metin": metin,
        "kaynak": f"https://karararama.yargitay.gov.tr/kararlar/{id}",
    }


if __name__ == "__main__":
    if os.environ.get("MCP_TRANSPORT", "stdio") == "stdio":
        mcp.run(transport="stdio", show_banner=False)
    else:
        # MCP_PATH'i tahmin edilemez bir değere ayarlayın (örn. /mcp-9f3k2x...): adresi bilmeyen kullanamaz.
        mcp.run(transport="http", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")),
                path=os.environ.get("MCP_PATH", "/mcp"))
