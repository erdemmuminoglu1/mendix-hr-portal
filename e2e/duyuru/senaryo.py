"""Hedefli duyurular, son okuma tarihi, yeniden onay (Edge, gercek kullanicilar).
A) ik1 iki zorunlu duyuru yayinlar: Manisa + beyaz yaka; Manisa + mavi yaka (son okuma tarihi gecmis)
B) calisan1 (Manisa, mavi yaka) yalnizca ikincisini gorur (arayuz + sunucu); kart kirmizi, ana sayfada "gecti"
C) calisan1 gecikme uyarisini gorur, okur
D) ik1 metni degistirir -> yeni surum mesaji
E) calisan1 duyuruyu yeniden okunacaklarda gorur, "guncellendi" uyarisi, yeniden onaylar
F) ik1 okuma durumu: hedef / okuyan / geciken kartlari, Gecikenler filtresi
G) yonetici1 (Manisa, mavi yaka) da ikinciyi gorur, birinciyi gormez
"""
import json, os, re, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "izin"))
from ortak import tarayici, giris, git, cikis
from playwright.sync_api import sync_playwright

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "deployment", "web", "dist", "pages")
SONUC = []
EK = str(int(time.time()))[-4:]
BEYAZ = f"P2 Beyaz yaka Manisa {EK}"
MAVI = f"P2 Mavi yaka Manisa {EK}"


def kontrol(ad, kosul, detay=""):
    SONUC.append(bool(kosul))
    print(("PASS " if kosul else "FAIL ") + ad + (f"  [{str(detay)[:300]}]" if detay and not kosul else ""), flush=True)


def ekran(page, ad):
    page.screenshot(path=os.path.join(OUT, ad + ".png"), full_page=True)


def mesaj_kapat(page):
    ok = page.get_by_role("button", name=re.compile("^(OK|Tamam)$", re.I)).last
    ok.wait_for(timeout=20000)
    dlg = page.locator(".modal-dialog:has(button:text-is('Tamam')), .modal-dialog:has(button:text-is('OK'))").last
    metin = dlg.locator(".modal-body, .mx-dialog-body").first.inner_text().strip()
    ok.click()
    page.wait_for_load_state("networkidle")
    return metin


def secim(page, widget, secenek, coklu=False):
    page.locator(f".mx-name-{widget} input.widget-combobox-input").click()
    page.get_by_role("option", name=secenek, exact=True).click()
    if coklu:
        page.keyboard.press("Escape")
    page.wait_for_load_state("networkidle")


def yaz(page, widget, metin, alan="input"):
    el = page.locator(f".mx-name-{widget} {alan}").first
    el.fill(metin)
    el.press("Tab")
    page.wait_for_load_state("networkidle")


def satirlar(page, grid):
    return page.locator(f".mx-name-{grid} [role=row]").filter(has=page.locator("[role=gridcell]"))


def grid_op(sayfa, grid):
    js = open(os.path.join(DIST, sayfa + ".js"), encoding="utf-8").read()
    return re.search(re.escape(sayfa.split(".")[1] + "." + grid) + r'".{0,160}?operationId:"([^"]+)"', js).group(1)


def tekrar_gonder(page, op, sayfa_url):
    token = {}
    page.on("request", lambda r: "/xas/" in r.url and r.headers.get("x-csrf-token") and token.setdefault("t", r.headers["x-csrf-token"]))
    git(page, sayfa_url)
    body = {"action": "runtimeOperation", "operationId": op, "params": {},
            "options": {"offset": 0, "amount": 200, "sort": [], "wantCount": True, "extraXpath": ""},
            "changes": {}, "objects": []}
    r = page.evaluate("""async ([body, token]) => {
        const r = await fetch('/xas/', {method: 'POST', credentials: 'same-origin',
            headers: {'Content-Type': 'application/json', 'X-Csrf-Token': token}, body: JSON.stringify(body)});
        return {status: r.status, text: await r.text()};
    }""", [body, token.get("t", "")])
    j = json.loads(r["text"])
    return r["status"], (j.get("objects") or []) + (j.get("partialObjects") or [])


def duyuru_yayinla(ik, baslik, icerik, yaka, yayin=None, son_okuma=None):
    git(ik, "duyuru-yonetimi")
    ik.locator(".mx-name-btnDuyuruYeni").click()
    ik.wait_for_selector(".mx-name-tbDuyuruBaslik", timeout=15000)
    yaz(ik, "tbDuyuruBaslik", baslik)
    secim(ik, "cbDuyuruKategori", "Politika")
    if yayin:
        yaz(ik, "dpDuyuruYayin", yayin)
    ik.locator(".mx-name-chkDuyuruZorunlu input").check()
    ik.wait_for_selector(".mx-name-dpDuyuruSonOkuma", timeout=10000)
    if son_okuma:
        yaz(ik, "dpDuyuruSonOkuma", son_okuma)
    secim(ik, "cbDuyuruLokasyon", "Manisa (OSB Fabrika)")
    secim(ik, "cbDuyuruYaka", yaka)
    yaz(ik, "taDuyuruDuzenleIcerik", icerik, "textarea")
    ekran(ik, "a_duzenle_" + yaka.split()[0].lower())
    ik.locator(".mx-name-btnDuyuruKaydet").click()
    return mesaj_kapat(ik)


def okunacaklar(page):
    git(page, "duyurular")
    page.wait_for_timeout(1200)
    return page.locator(".mx-name-lvOkunacak").inner_text()


with sync_playwright() as p:
    browser, ctx_i = tarayici(p)
    ik = giris(ctx_i, "ik1")
    calisan = giris(browser.new_context(viewport={"width": 1366, "height": 900}), "calisan1")
    yonetici = giris(browser.new_context(viewport={"width": 1366, "height": 900}), "yonetici1")

    # A
    m1 = duyuru_yayinla(ik, BEYAZ, "Beyaz yaka Manisa calisanlari icin talimat.", "Beyaz Yaka")
    kontrol("A: beyaz yaka duyurusu kaydedildi", m1.startswith("Duyuru kaydedildi"), m1)
    m2 = duyuru_yayinla(ik, MAVI, "Mavi yaka Manisa calisanlari icin is guvenligi talimati, surum 1.", "Mavi Yaka",
                        yayin="01.11.2026 09:00", son_okuma="03.11.2026 17:00")
    kontrol("A: mavi yaka duyurusu kaydedildi", m2.startswith("Duyuru kaydedildi"), m2)
    git(ik, "duyuru-yonetimi")
    satir = satirlar(ik, "dgDuyuruYonetim").filter(has_text=MAVI).first.inner_text().replace("\n", " | ")
    kontrol("A: listede son okuma tarihi, surum 1, hedefli", "03.11.2026" in satir and "Evet" in satir, satir)

    # B
    ok = okunacaklar(calisan)
    kontrol("B: calisan1 mavi yaka duyurusunu okunacaklarda gorur", MAVI in ok, ok)
    kontrol("B: calisan1 beyaz yaka duyurusunu gormez", BEYAZ not in calisan.locator(".mx-page").inner_text())
    kart = calisan.locator(".mx-name-ctnOkunacakKart").filter(has_text=MAVI).first
    kontrol("B: gecikmis kart kirmizi + 'Son okuma tarihi gecti'", "alert-danger" in (kart.get_attribute("class") or "") and "geçti" in kart.inner_text(), kart.inner_text())
    ekran(calisan, "b_duyurular_calisan1")
    st, objs = tekrar_gonder(calisan, grid_op("Icerik.Duyurular", "dgDuyurular"), "duyurular")
    basliklar = [o["attributes"]["Baslik"]["value"] for o in objs]
    alanlar = set().union(*[set(o["attributes"].keys()) for o in objs]) if objs else set()
    kontrol("B: sunucu: calisan1 istegi beyaz yaka duyurusunu dondurmez, mavi yakayi dondurur", BEYAZ not in basliklar and MAVI in basliklar, f"HTTP {st}, {basliklar}")
    kontrol("B: sunucu: hedef kitle listesi ve surum metni calisana gonderilmez", not ({"Icerik.Duyuru_Hedef", "SurumIcerigi"} & alanlar), sorted(alanlar))
    git(calisan, "anasayfa")
    calisan.wait_for_selector(".mx-name-txtKartDuyuru", timeout=15000)
    calisan.wait_for_timeout(800)
    gec = calisan.locator(".mx-name-txtKartDuyuruGeciken")
    kontrol("B: ana sayfada gecikme notu", gec.count() > 0 and "geçti" in gec.inner_text(), gec.inner_text() if gec.count() else "yok")
    ekran(calisan, "b_anasayfa_calisan1")

    # C
    okunacaklar(calisan)
    calisan.locator(".mx-name-ctnOkunacakKart").filter(has_text=MAVI).first.click()
    calisan.wait_for_selector(".mx-name-btnOkudum", timeout=15000)
    kontrol("C: detayda gecikme uyarisi", calisan.locator(".mx-name-ctnGecikti").is_visible())
    ekran(calisan, "c_detay_gecikti")
    calisan.locator(".mx-name-btnOkudum").click()
    calisan.wait_for_selector(".mx-name-txtOkundu", timeout=15000)
    kontrol("C: okundu, buton gizlendi", calisan.locator(".mx-name-btnOkudum").count() == 0)
    kontrol("C: okunduktan sonra mavi yaka okunacaklarda yok", MAVI not in okunacaklar(calisan))

    # D
    git(ik, "duyuru-yonetimi")
    satirlar(ik, "dgDuyuruYonetim").filter(has_text=MAVI).first.locator(".mx-name-lbDuyuruDuzenle").click()
    ik.wait_for_selector(".mx-name-taDuyuruDuzenleIcerik", timeout=15000)
    yaz(ik, "taDuyuruDuzenleIcerik", "Mavi yaka Manisa calisanlari icin is guvenligi talimati, surum 2: baret zorunlu.", "textarea")
    ik.locator(".mx-name-btnDuyuruKaydet").click()
    m3 = mesaj_kapat(ik)
    kontrol("D: icerik degisince yeni surum mesaji", "yeni sürüm" in m3, m3)

    # E
    ok = okunacaklar(calisan)
    kontrol("E: guncellenen duyuru yeniden okunacaklarda", MAVI in ok, ok)
    calisan.locator(".mx-name-ctnOkunacakKart").filter(has_text=MAVI).first.click()
    calisan.wait_for_selector(".mx-name-btnOkudum", timeout=15000)
    kontrol("E: 'siz onayladiktan sonra guncellendi' uyarisi", calisan.locator(".mx-name-ctnEskiSurum").is_visible())
    kontrol("E: 'Surum 2' bilgisi", "Sürüm 2" in calisan.locator(".mx-name-txtDuyuruSurum").inner_text())
    kontrol("E: yeni metin gorunuyor", "baret zorunlu" in calisan.locator(".mx-name-dvDuyuru").inner_text())
    ekran(calisan, "e_detay_yeni_surum")
    calisan.locator(".mx-name-btnOkudum").click()
    calisan.wait_for_selector(".mx-name-txtOkundu", timeout=15000)
    kontrol("E: yeni surum onaylandi", calisan.locator(".mx-name-btnOkudum").count() == 0)

    # F
    git(ik, "duyuru-yonetimi")
    satirlar(ik, "dgDuyuruYonetim").filter(has_text=MAVI).first.locator(".mx-name-lbDuyuruOkuma").click()
    ik.wait_for_selector(".mx-name-txtOkumaHedef", timeout=15000)
    ik.wait_for_timeout(800)
    hedef = int(ik.locator(".mx-name-txtOkumaHedef").inner_text().split()[0])
    okuyan = int(ik.locator(".mx-name-txtOkumaOkuyan").inner_text().strip())
    geciken = int(ik.locator(".mx-name-txtOkumaGeciken").inner_text().strip())
    kontrol("F: hedef > 1, okuyan 1, geciken = hedef - 1", hedef > 1 and okuyan == 1 and geciken == hedef - 1, (hedef, okuyan, geciken))
    kemal = satirlar(ik, "dgOkumaSatirlari").filter(has_text="Kemal").first.inner_text()
    kontrol("F: Kemal 'Okudu'", "Okudu" in kemal, kemal)
    ekran(ik, "f_okuma_durumu")
    ik.locator(".mx-name-rbOkumaFiltre").get_by_text("Gecikenler", exact=True).click()
    ik.wait_for_timeout(1500)
    sayi = satirlar(ik, "dgOkumaSatirlari").count()
    metin = ik.locator(".mx-name-dgOkumaSatirlari").inner_text()
    kontrol("F: Gecikenler filtresi: satir sayisi = geciken, Kemal yok", sayi == geciken and "Kemal" not in metin, (sayi, geciken))
    ekran(ik, "f_okuma_gecikenler")

    # G
    ok = okunacaklar(yonetici)
    kontrol("G: yonetici1 (Manisa, mavi yaka) mavi yaka duyurusunu gorur, beyaz yakayi gormez",
            MAVI in ok and BEYAZ not in yonetici.locator(".mx-page").inner_text(), ok)

    for pg in (ik, calisan, yonetici):
        cikis(pg)
    browser.close()
print(f"\n{sum(SONUC)}/{len(SONUC)}")
