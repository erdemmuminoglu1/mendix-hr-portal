"""Ekip izin takvimi - calisan1, yonetici1, ik1; ay degistirme; gizlilik; mobil."""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "izin"))
from ortak import giris, git, cikis
from playwright.sync_api import sync_playwright

OUT = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(OUT, exist_ok=True)
sonuc = []
DOLU = ["takvim-Izinli", "takvim-YarimGun", "takvim-OnayBekliyor"]


def kontrol(ad, ok, detay=""):
    sonuc.append(ok)
    print(("OK  " if ok else "HATA") + " " + ad + ("" if ok else "  -> " + str(detay)[:300]))


def hucreler(pg):
    pg.wait_for_selector(".mx-name-lvTakvim .takvim-hucre", timeout=30000)
    pg.wait_for_timeout(800)
    return pg.evaluate("""() => Array.from(document.querySelectorAll('.mx-name-lvTakvim .takvim-hucre'))
        .map(e => ({c: e.className, t: e.innerText.trim()}))""")


def adlar(h):
    return [x["t"] for x in h if "takvim-Ad" in x["c"]]


def dolu(h):
    return [x for x in h if "takvim-Gun" in x["c"] and any(k in x["c"] for k in DOLU)]


def mesaj_kapat(page):
    ok = page.get_by_role("button", name=re.compile("^(OK|Tamam)$", re.I)).last
    ok.wait_for(timeout=15000)
    metin = page.locator(".modal-dialog .modal-body, .mx-dialog-body").last.inner_text().strip()
    ok.click()
    page.wait_for_load_state("networkidle")
    return metin


def tarih_gir(page, widget, tarih):
    inp = page.locator(f".mx-name-{widget} input").first
    inp.click(); inp.fill(tarih); inp.press("Tab")


def talep_gonder(page, tur, bas, bit, aciklama):
    git(page, "izinlerim")
    page.locator(".mx-name-btnYeni").click()
    page.wait_for_selector(".mx-name-cbTur", timeout=15000)
    page.locator(".mx-name-cbTur").click()
    page.get_by_role("option", name=tur).click()
    tarih_gir(page, "dpBaslangic", bas)
    tarih_gir(page, "dpBitis", bit)
    page.locator(".mx-name-taAciklama textarea").fill(aciklama)
    page.locator(".mx-name-taAciklama textarea").press("Tab")
    page.wait_for_load_state("networkidle")
    page.locator(".mx-name-btnGonder").click()
    return mesaj_kapat(page)


def hazirla(b):
    """Veri: calisan1 16-18.11.2026 yillik (yonetici1 onaylar) + 25.11.2026 mazeret (onay bekler). Varsa atlanir."""
    ctx = b.new_context(viewport={"width": 1366, "height": 900})
    c = giris(ctx, "calisan1")
    git(c, "izin-takvimi")
    if dolu(hucreler(c)):
        print("veri zaten var, hazirlik atlandi"); cikis(c); ctx.close(); return
    print("talep 1:", talep_gonder(c, "Yıllık İzin", "16.11.2026", "18.11.2026", "Takvim testi"))
    print("talep 2:", talep_gonder(c, "Mazeret İzni", "25.11.2026", "25.11.2026", "Takvim testi bekleyen"))
    cikis(c); ctx.close()
    ctx = b.new_context(viewport={"width": 1366, "height": 900})
    y = giris(ctx, "yonetici1")
    git(y, "izin-onay")
    y.locator(".mx-name-dgEkip [role=row]").filter(has_text="16.11.2026").first.locator(".mx-name-lbEkipDetay").click()
    y.wait_for_selector(".mx-name-btnYoneticiOnayla", timeout=15000)
    y.locator(".mx-name-btnYoneticiOnayla").click()
    print("onay:", mesaj_kapat(y))
    cikis(y); ctx.close()


with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    hazirla(b)
    for kul in ["calisan1", "yonetici1", "ik1"]:
        ctx = b.new_context(viewport={"width": 1366, "height": 900})
        pg = giris(ctx, kul)
        menu = pg.locator(".region-sidebar").first.inner_text()
        git(pg, "izin-takvimi")
        h = hucreler(pg)
        ay = pg.locator(".mx-name-txtTakvimAy").inner_text().strip()
        kapsam = pg.locator(".mx-name-txtTakvimKapsam").inner_text().strip()
        print(f"--- {kul}: ay={ay} | kapsam={kapsam} | satir={len(adlar(h))} | dolu hucre={len(dolu(h))} | isaretler={sorted(set(x['t'] for x in dolu(h)))}")
        print("    kisiler:", ", ".join(adlar(h)))
        pg.screenshot(path=os.path.join(OUT, f"{kul}_bu_ay.png"), full_page=True)
        if kul == "calisan1":
            kontrol("calisan1: Kasim'da 3 izinli gun, isaret yalniz •", len(dolu(h)) == 3 and {x["t"] for x in dolu(h)} == {"•"}, [(x["t"], x["c"]) for x in dolu(h)])
        if kul == "yonetici1":
            bek = [x for x in dolu(h) if "OnayBekliyor" in x["c"]]
            kontrol("yonetici1: 3 onayli (Y) + 1 onay bekleyen (M)", len(dolu(h)) == 4 and len(bek) == 1 and bek[0]["t"] == "M"
                    and {x["t"] for x in dolu(h) if "Izinli" in x["c"]} == {"Y"}, [(x["t"], x["c"]) for x in dolu(h)])
            liste = pg.locator(".mx-name-lvTakvimIzinler").inner_text()
            kontrol("yonetici1: listede tur ve durum", "Yıllık İzin" in liste and "Bekliyor" in liste, liste.replace(chr(10), " | "))

        pg.locator(".mx-name-btnTakvimSonraki").click()
        pg.wait_for_timeout(1500)
        h2 = hucreler(pg)
        ay2 = pg.locator(".mx-name-txtTakvimAy").inner_text().strip()
        liste2 = pg.locator(".mx-name-lvTakvimIzinler").inner_text().replace("\n", " | ")[:400]
        print(f"    sonraki ay={ay2} | dolu hucre={len(dolu(h2))} | isaretler={sorted(set(x['t'] for x in dolu(h2)))}")
        print("    liste:", liste2)
        pg.screenshot(path=os.path.join(OUT, f"{kul}_sonraki_ay.png"), full_page=True)
        kontrol(f"{kul}: ay degisti", ay2 != ay, (ay, ay2))
        kontrol(f"{kul}: menude Izin takvimi", "İzin takvimi" in menu)
        if kul == "calisan1":
            tum = dolu(h) + dolu(h2)
            kontrol("calisan1: izin turu gorunmez (yalniz •)", all(x["t"] in ("•", "") for x in tum), sorted(set(x["t"] for x in tum)))
            kontrol("calisan1: onay bekleyen gorunmez", not [x for x in h + h2 if "OnayBekliyor" in x["c"]])
            kontrol("calisan1: listede tur/durum yok", "Onay" not in liste2 and "İzin ·" not in liste2, liste2)
        if kul == "ik1":
            pg.locator(".mx-name-cbTakvimBirim").click()
            pg.wait_for_timeout(500)
            pg.get_by_role("option", name="Üretim", exact=True).first.click()
            pg.wait_for_timeout(2000)
            h3 = hucreler(pg)
            k3 = pg.locator(".mx-name-txtTakvimKapsam").inner_text().strip()
            print(f"    Uretim: kapsam={k3} | satir={len(adlar(h3))}")
            kontrol("ik1: birim secimi takvimi yeniler", "Üretim" in k3 and len(adlar(h3)) > 0, k3)
            pg.screenshot(path=os.path.join(OUT, "ik1_uretim.png"), full_page=True)
        cikis(pg)
        ctx.close()

    ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    pg = giris(ctx, "yonetici1")
    git(pg, "izin-takvimi")
    hucreler(pg)
    tasma = pg.evaluate("() => document.documentElement.scrollWidth > window.innerWidth + 1")
    kontrol("mobil: sayfa yatay tasmiyor (tablo kendi icinde kayar)", not tasma)
    pg.screenshot(path=os.path.join(OUT, "mobil_yonetici1.png"), full_page=False)
    cikis(pg)
    ctx.close()
    b.close()
print(f"\n{sum(sonuc)}/{len(sonuc)}")
