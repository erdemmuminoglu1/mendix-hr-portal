"""Sunucu tarafi gizlilik kontrolu: IK'ya ozel 'Tum izin talepleri' gridinin veri istegini
(runtimeOperation) baska bir kullanicinin oturumuyla tekrar gonderir."""
import json, re, os
from ortak import *

DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "deployment", "web", "dist", "pages", "Izin.Tum_IzinTalepleri.js")


def ik_grid_op():
    js = open(DIST, encoding="utf-8").read()
    return re.search(r'Tum_IzinTalepleri\.dgTum".{0,120}?operationId:"([^"]+)"', js).group(1)


def tekrar_gonder(page, op):
    """Sayfanin kendi CSRF token'ini yakala, op'u ayni oturumla cagir."""
    token = {}
    page.on("request", lambda r: "/xas/" in r.url and r.headers.get("x-csrf-token") and token.setdefault("t", r.headers["x-csrf-token"]))
    git(page, "izinlerim")
    body = {"action": "runtimeOperation", "operationId": op, "params": {},
            "options": {"offset": 0, "amount": 100, "sort": [], "wantCount": True, "extraXpath": ""},
            "changes": {}, "objects": []}
    return page.evaluate("""async ([body, token]) => {
        const r = await fetch('/xas/', {method: 'POST', credentials: 'same-origin',
            headers: {'Content-Type': 'application/json', 'X-Csrf-Token': token}, body: JSON.stringify(body)});
        return {status: r.status, text: await r.text()};
    }""", [body, token.get("t", "")])


def ozet(sonuc):
    """(HTTP durumu, sunucunun bildirdigi kayit sayisi, donen kayitlarin sicil numaralari)"""
    try:
        j = json.loads(sonuc["text"])
    except Exception:
        return sonuc["status"], None, [sonuc["text"][:200]]
    objs = (j.get("objects") or []) + (j.get("partialObjects") or [])
    sicil = sorted(o["attributes"]["Izin.IzinTalebi_Calisan"]["attributes"]["SicilNo"]["value"] for o in objs)
    return sonuc["status"], j.get("count"), sicil


if __name__ == "__main__":
    op = ik_grid_op()
    print("IK grid operationId:", op)
    with sync_playwright() as p:
        browser, ctx = tarayici(p)
        for k in ["calisan1", "ik1"]:
            c = browser.new_context()
            pg = giris(c, k)
            print(k, "->", ozet(tekrar_gonder(pg, op)))
            cikis(pg)
        browser.close()
