"""Vitrin: her rol icin gezinti videosu (docs/video/*.webm). Salt okunur gezinti; uygulama :8080'de calisir olmali."""
import os, sys, glob, shutil
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "izin"))
from ortak import BASE, SIFRE
from playwright.sync_api import sync_playwright

HEDEF = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "docs", "video"))
GECICI = os.path.join(HEDEF, "_gecici")
os.makedirs(GECICI, exist_ok=True)

# (kullanici, dosya adi, [(sayfa url, bekleme ms, tiklanacak metin veya None)])
SENARYO = [
    ("calisan1", "01_calisan", [("anasayfa", 3500, None), ("izinlerim", 3500, None), ("izin-takvimi", 4000, None),
                                ("duyurular", 3500, None), ("bordrolarim", 3000, None), ("profilim", 3000, None)]),
    ("yonetici1", "02_yonetici", [("anasayfa", 3000, None), ("izin-onay", 3500, "İncele"), ("ekibim", 3500, None),
                                  ("izin-takvimi", 4000, None)]),
    ("ik1", "03_ik", [("anasayfa", 3500, None), ("calisanlar", 3500, None), ("tum-izin-talepleri", 3500, None),
                      ("izin-takvimi", 4000, None), ("belge-talepleri", 3500, None), ("duyuru-yonetimi", 3500, None),
                      ("rapor-birim-izin", 4000, None), ("rapor-izin-turu", 3500, None),
                      ("rapor-duyuru-okuma", 3500, None), ("rapor-belge-sureleri", 3500, None)]),
]

with sync_playwright() as p:
    for kullanici, ad, adimlar in SENARYO:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": 1366, "height": 768},
                                  record_video_dir=GECICI, record_video_size={"width": 1366, "height": 768})
        page = ctx.new_page()
        page.goto(BASE + "/login.html")
        page.wait_for_timeout(1200)
        page.fill("#usernameInput", kullanici)
        page.wait_for_timeout(500)
        page.fill("#passwordInput", SIFRE)
        page.wait_for_timeout(500)
        page.click("#loginButton")
        page.wait_for_selector(".mx-page", timeout=30000)
        page.wait_for_load_state("networkidle")
        for url, bekle, tikla in adimlar:
            page.goto(BASE + "/p/" + url)
            page.wait_for_selector(".mx-page", timeout=30000)
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(bekle)
            if tikla:
                try:
                    page.get_by_text(tikla, exact=True).first.click()
                    page.wait_for_load_state("networkidle")
                    page.wait_for_timeout(3500)
                    page.go_back()
                    page.wait_for_load_state("networkidle")
                    page.wait_for_timeout(1000)
                except Exception as e:
                    print("  tikla atlandi:", str(e)[:100])
            page.mouse.wheel(0, 400)
            page.wait_for_timeout(1200)
        try:
            page.evaluate("() => window.mx && mx.logout ? mx.logout() : null")
            page.wait_for_timeout(1500)
        except Exception:
            pass
        video = page.video
        ctx.close()
        browser.close()
        hedef = os.path.join(HEDEF, f"{ad}.webm")
        shutil.move(video.path(), hedef)
        print("OK  ", hedef, round(os.path.getsize(hedef) / 1024), "KB")

shutil.rmtree(GECICI, ignore_errors=True)
