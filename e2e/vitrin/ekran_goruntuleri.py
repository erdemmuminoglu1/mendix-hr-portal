"""Vitrin: README ve vaka calismasi icin temiz ekran goruntuleri (docs/ekran/). Uygulama :8080'de calisir olmali."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "izin"))
from ortak import giris, git, cikis, tarayici
from playwright.sync_api import sync_playwright

HEDEF = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "docs", "ekran"))
os.makedirs(HEDEF, exist_ok=True)

# (kullanici, sayfa url, dosya adi)
SAYFALAR = [
    ("calisan1", "anasayfa", "01_calisan_anasayfa"),
    ("calisan1", "izinlerim", "02_calisan_izinlerim"),
    ("calisan1", "izin-takvimi", "03_calisan_takvim"),
    ("calisan1", "duyurular", "04_calisan_duyurular"),
    ("calisan1", "bordrolarim", "05_calisan_bordrolarim"),
    ("yonetici1", "izin-onay", "06_yonetici_onay_bekleyenler"),
    ("yonetici1", "ekibim", "07_yonetici_ekibim"),
    ("ik1", "anasayfa", "08_ik_anasayfa"),
    ("ik1", "calisanlar", "09_ik_calisanlar"),
    ("ik1", "tum-izin-talepleri", "10_ik_tum_talepler"),
    ("ik1", "izin-takvimi", "11_ik_takvim"),
    ("ik1", "duyuru-yonetimi", "12_ik_duyuru_yonetimi"),
    ("ik1", "belge-talepleri", "13_ik_belge_talepleri"),
    ("ik1", "rapor-birim-izin", "14_rapor_birim_izin"),
    ("ik1", "rapor-izin-turu", "15_rapor_izin_turu"),
    ("ik1", "rapor-duyuru-okuma", "16_rapor_duyuru_okuma"),
    ("ik1", "rapor-belge-sureleri", "17_rapor_belge_sureleri"),
    ("ik1", "denetim-kayitlari", "18_ik_denetim_kayitlari"),
]
MOBIL = [("calisan1", "anasayfa", "m1_mobil_anasayfa"), ("calisan1", "izinlerim", "m2_mobil_izinlerim"),
         ("yonetici1", "izin-onay", "m3_mobil_onay")]


def cek(p, kullanici, liste, mobil=False):
    browser, ctx = tarayici(p, mobil=mobil)
    page = giris(ctx, kullanici)
    for kul, url, ad in liste:
        if kul != kullanici:
            continue
        try:
            git(page, url)
            page.wait_for_timeout(1200)
            page.screenshot(path=os.path.join(HEDEF, ad + ".png"), full_page=False)
            print("OK  ", ad)
        except Exception as e:
            print("HATA", ad, str(e)[:150])
    cikis(page)
    browser.close()


with sync_playwright() as p:
    for k in ("calisan1", "yonetici1", "ik1"):
        cek(p, k, SAYFALAR)
    for k in ("calisan1", "yonetici1"):
        cek(p, k, MOBIL, mobil=True)
