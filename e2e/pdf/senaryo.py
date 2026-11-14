"""PDF izin formu + otomatik calisma belgesi (Edge, gercek kullanicilar).
A) calisan1 onaylanmis izin talebinin detayinda "Izin formu (PDF)" butonunu gorur ve PDF'i indirir
B) onaylanmamis talepte buton yok
C) calisan1 calisma belgesi + maas yazisi talebi acar
D) ik1 Bekleyen sekmesinde: calisma belgesinde "Otomatik hazirla" var, maas yazisinda yok; otomatik hazirlar
E) calisan1 hazir calisma belgesini indirir (PDF, Turkce metin)
PDF metni PyMuPDF ile okunur (PYLIB ortam degiskeni: pymupdf'in kurulu oldugu klasor); sayfa PNG'ye cizilir.
"""
import os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "izin"))
if os.environ.get("PYLIB"):
    sys.path.append(os.environ["PYLIB"])
import pymupdf as fitz
from ortak import tarayici, giris, git, cikis
from playwright.sync_api import sync_playwright

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
SONUC = []


def kontrol(ad, kosul, detay=""):
    SONUC.append(bool(kosul))
    print(("PASS " if kosul else "FAIL ") + ad + (f"  [{str(detay)[:400]}]" if detay and not kosul else ""), flush=True)


def ekran(page, ad):
    page.screenshot(path=os.path.join(OUT, ad + ".png"), full_page=True)


def mesaj_kapat(page):
    ok = page.get_by_role("button", name=re.compile("^(OK|Tamam)$", re.I)).last
    ok.wait_for(timeout=30000)
    dlg = page.locator(".modal-dialog:has(button:text-is('Tamam')), .modal-dialog:has(button:text-is('OK'))").last
    metin = dlg.locator(".modal-body, .mx-dialog-body").first.inner_text().strip()
    ok.click()
    page.wait_for_load_state("networkidle")
    return metin


def secim(page, widget, secenek):
    page.locator(f".mx-name-{widget} input.widget-combobox-input").click()
    page.get_by_role("option", name=secenek, exact=True).click()
    page.wait_for_load_state("networkidle")


def satirlar(page, grid):
    return page.locator(f".mx-name-{grid} [role=row]").filter(has=page.locator("[role=gridcell]"))


def indir(page, locator, ad):
    with page.expect_download(timeout=60000) as d:
        locator.click()
    dl = d.value
    yol = os.path.join(OUT, ad + ".pdf")
    dl.save_as(yol)
    page.wait_for_timeout(1000)
    return dl.suggested_filename, yol


def pdf_oku(yol, png):
    doc = fitz.open(yol)
    metin = "\n".join(p.get_text() for p in doc)
    doc[0].get_pixmap(dpi=110).save(os.path.join(OUT, png + ".png"))
    return doc.page_count, metin


def belge_talebi(page, tur, aciklama):
    git(page, "belgelerim")
    page.locator(".mx-name-btnBelgeYeni").click()
    page.wait_for_selector(".mx-name-cbBelgeTuru", timeout=15000)
    secim(page, "cbBelgeTuru", tur)
    page.locator(".mx-name-taBelgeAciklama textarea").fill(aciklama)
    page.locator(".mx-name-taBelgeAciklama textarea").press("Tab")
    page.wait_for_load_state("networkidle")
    page.locator(".mx-name-btnTalepGonder").click()
    return mesaj_kapat(page)


with sync_playwright() as p:
    browser, ctx = tarayici(p)
    calisan = giris(ctx, "calisan1")

    # ---------- A) Izin formu ----------
    git(calisan, "izinlerim")
    onayli = satirlar(calisan, "dgTaleplerim").filter(has_text="Onaylandı")
    kontrol("A: calisan1'in onaylanmis izin talebi var", onayli.count() > 0)
    onayli.first.locator(".mx-name-lbDetay").click()
    calisan.wait_for_selector(".mx-name-dvDetay", timeout=15000)
    calisan.wait_for_load_state("networkidle")
    calisan.locator(".mx-name-btnFormIndir").wait_for(timeout=15000)
    kontrol("A: detayda 'Izin formu (PDF)' butonu", calisan.locator(".mx-name-btnFormIndir").count() == 1)
    ekran(calisan, "a1_izin_detay_form_butonu")
    ad, yol = indir(calisan, calisan.locator(".mx-name-btnFormIndir"), "izin_formu")
    kontrol("A: dosya adi Izin_Formu_<sicil>_<tarih>.pdf", re.fullmatch(r"Izin_Formu_\w+_\d{8}\.pdf", ad), ad)
    kontrol("A: gecerli PDF", open(yol, "rb").read(5) == b"%PDF-")
    sayfa, metin = pdf_oku(yol, "a2_izin_formu_pdf")
    kontrol("A: PDF basligi ve bolumler", all(x in metin for x in ["İZİN FORMU", "Çalışan bilgileri", "İzin bilgileri", "Onaylar"]), metin)
    kontrol("A: Turkce karakterler metinde (ç, ş, ı, İ, ğ)", all(x in metin for x in ["ç", "ş", "ı", "İ"]), metin)
    kontrol("A: onay durumu ve onaylayan satiri", "Onaylandı" in metin and ("Yönetici onayı" in metin or "Onaylayan" in metin), metin)
    kontrol("A: alt bilgi + sayfa numarasi", "tarihinde oluşturulmuştur" in metin and "Sayfa 1 / 1" in metin, metin)

    # ---------- B) Onaylanmamis talepte buton yok ----------
    git(calisan, "izinlerim")
    diger = satirlar(calisan, "dgTaleplerim").filter(has_text=re.compile("Bekliyor|Yönetici Onayladı|Reddedildi|İptal|Taslak"))
    if diger.count() > 0:
        diger.first.locator(".mx-name-lbDetay").click()
        calisan.wait_for_selector(".mx-name-dvDetay", timeout=15000)
        calisan.wait_for_load_state("networkidle")
        calisan.locator(".mx-name-dvYetki").wait_for(timeout=15000)
        kontrol("B: onaylanmamis talepte form butonu yok", calisan.locator(".mx-name-btnFormIndir").count() == 0)
    else:
        print("SKIP B: onaylanmamis talep yok")

    # ---------- C) Belge talepleri ----------
    m = belge_talebi(calisan, "Çalışma Belgesi", "P3 otomatik belge")
    kontrol("C: calisma belgesi talebi gonderildi", "İK'ya iletildi" in m, m)
    m = belge_talebi(calisan, "Maaş Yazısı", "P3 maas yazisi")
    kontrol("C: maas yazisi talebi gonderildi", "İK'ya iletildi" in m, m)

    # ---------- D) IK otomatik hazirlar ----------
    ctx_ik = browser.new_context(viewport={"width": 1366, "height": 900})
    ik = giris(ctx_ik, "ik1")
    git(ik, "belge-talepleri")
    cal = satirlar(ik, "dgBekleyen").filter(has_text="P3 otomatik belge").first
    maas = satirlar(ik, "dgBekleyen").filter(has_text="P3 maas yazisi").first
    kontrol("D: calisma belgesinde 'Otomatik hazirla' var", cal.locator(".mx-name-btnBekleyenOtomatik").count() == 1)
    kontrol("D: maas yazisinda 'Otomatik hazirla' yok", maas.locator(".mx-name-btnBekleyenOtomatik").count() == 0)
    ekran(ik, "d1_belge_talepleri_otomatik")
    cal.locator(".mx-name-btnBekleyenOtomatik").click()
    m = mesaj_kapat(ik)
    kontrol("D: hazirlandi mesaji", "Çalışma belgesi hazırlandı" in m, m)
    kontrol("D: talep Bekleyen listesinden cikti", satirlar(ik, "dgBekleyen").filter(has_text="P3 otomatik belge").count() == 0)
    cikis(ik)

    # ---------- E) Calisan indirir ----------
    git(calisan, "belgelerim")
    satir = satirlar(calisan, "dgBelgeTaleplerim").filter(has_text="P3 otomatik belge").first
    kontrol("E: calisan1'de Hazirlandi + Indir", "Hazırlandı" in satir.inner_text() and satir.locator(".mx-name-btnBelgeIndir").count() == 1, satir.inner_text())
    ad, yol = indir(calisan, satir.locator(".mx-name-btnBelgeIndir"), "calisma_belgesi")
    kontrol("E: dosya adi Calisma_Belgesi_<sicil>_<tarih>.pdf", re.fullmatch(r"Calisma_Belgesi_\w+_\d{8}\.pdf", ad), ad)
    sayfa, metin = pdf_oku(yol, "e1_calisma_belgesi_pdf")
    kontrol("E: baslik ve beyan cumlesi", "ÇALIŞMA BELGESİ" in metin and "çalışmaktadır" in metin and "İnsan Kaynakları" in metin, metin)
    kontrol("E: calisan bilgileri (sicil, ise giris)", "Sicil no" in metin and "İşe giriş tarihi" in metin, metin)
    cikis(calisan)
    browser.close()

print(f"\n{sum(SONUC)}/{len(SONUC)} kontrol gecti")
sys.exit(0 if all(SONUC) else 1)
