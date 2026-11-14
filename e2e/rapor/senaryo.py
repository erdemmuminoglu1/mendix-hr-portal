"""IK raporlari (Edge, gercek kullanicilar).
A) ik1 menude "Raporlar" grubunu gorur; dort rapor sayfasi acilir ve satir listeler
B) calisan1 ve yonetici1 rapor sayfalarina giremez / menude Raporlar yok
C) ik1 birim raporunda Yil / Birim filtresi calisir
"""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "izin"))
from ortak import tarayici, giris, git, cikis, menu_metni, BASE
from playwright.sync_api import sync_playwright

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
SONUC = []
RAPORLAR = [
    ("rapor-birim-izin", "dgRaporBirim", "Birim bazında izin"),
    ("rapor-izin-turu", "dgRaporTur", "İzin türü dağılımı"),
    ("rapor-duyuru-okuma", "dgRaporDuyuru", "Duyuru okuma oranları"),
    ("rapor-belge-sureleri", "dgRaporBelge", "Belge talebi süreleri"),
]


def kontrol(ad, kosul, detay=""):
    SONUC.append(bool(kosul))
    print(("PASS " if kosul else "FAIL ") + ad + (f"  [{str(detay)[:400]}]" if detay and not kosul else ""), flush=True)


def satirlar(page, grid):
    return page.locator(f".mx-name-{grid} [role=row]").filter(has=page.locator("[role=gridcell]"))


with sync_playwright() as p:
    # A + C: ik1
    browser, ctx = tarayici(p)
    page = giris(ctx, "ik1")
    metin = menu_metni(page)
    kontrol("A1 ik1 menusunde 'Raporlar' var", "Raporlar" in metin, metin[:200])
    for url, grid, ad in RAPORLAR:
        git(page, url)
        try:
            page.wait_for_selector(f".mx-name-{grid}", timeout=20000)
            page.wait_for_timeout(1500)
        except Exception as e:
            kontrol(f"A {url}: grid bulundu", False, e)
            continue
        adet = satirlar(page, grid).count()
        page.screenshot(path=os.path.join(OUT, url + ".png"), full_page=True)
        kontrol(f"A {url}: satir sayisi > 0 ({adet})", adet > 0)
    git(page, "rapor-birim-izin")
    page.wait_for_selector(".mx-name-dgRaporBirim")
    page.wait_for_timeout(1500)
    toplam = satirlar(page, "dgRaporBirim").count()
    kutu = page.locator(".mx-name-tfRaporBirimAd input").first
    kutu.fill("zzzyok")
    kutu.press("Enter")
    page.wait_for_timeout(2000)
    bos = satirlar(page, "dgRaporBirim").count()
    kontrol(f"C eslesmeyen birim filtresi 0 satir ({toplam} -> {bos})", toplam > 0 and bos == 0)
    # D: Excel'e aktar butonlari .xlsx indirir
    BTN = {"rapor-birim-izin": "btnExcelBirim", "rapor-izin-turu": "btnExcelTur",
           "rapor-duyuru-okuma": "btnExcelDuyuru", "rapor-belge-sureleri": "btnExcelBelge"}
    for url, grid, ad in RAPORLAR:
        git(page, url)
        page.wait_for_selector(f".mx-name-{grid}", timeout=20000)
        page.wait_for_timeout(1500)
        try:
            with page.expect_download(timeout=60000) as d:
                page.locator(f".mx-name-{BTN[url]}").click()
            dl = d.value
            yol = os.path.join(OUT, url + ".xlsx")
            dl.save_as(yol)
            ok = dl.suggested_filename.endswith(".xlsx") and os.path.getsize(yol) > 3000
            kontrol(f"D {url}: Excel indi ({dl.suggested_filename}, {os.path.getsize(yol)} bayt)", ok)
        except Exception as e:
            kontrol(f"D {url}: Excel indi", False, e)
    cikis(page); browser.close()
    # B: calisan1, yonetici1 (yetkisiz sayfa 403 ile giris sayfasina yonlendirilir; her URL icin yeni oturum)
    for kul in ("calisan1", "yonetici1"):
        browser, ctx = tarayici(p)
        page = giris(ctx, kul)
        metin = menu_metni(page)
        kontrol(f"B {kul}: menude 'Raporlar' yok", "Raporlar" not in metin, metin[:200])
        for url, grid, ad in RAPORLAR:
            page.goto(BASE + "/p/" + url)
            page.wait_for_timeout(3000)
            kontrol(f"B {kul}: {url} reddedilir", "messageCode=403" in page.url or page.locator(f".mx-name-{grid}").count() == 0, page.url)
            page.goto(BASE + "/")
            page.wait_for_timeout(2000)
            if page.locator("#usernameInput").count():
                page.fill("#usernameInput", kul)
                page.fill("#passwordInput", "Karacam-Test-2026")
                page.click("#loginButton")
                page.wait_for_selector(".mx-page", timeout=30000)
        cikis(page); browser.close()

print(f"{sum(SONUC)}/{len(SONUC)} kontrol gecti")
sys.exit(0 if all(SONUC) else 1)
