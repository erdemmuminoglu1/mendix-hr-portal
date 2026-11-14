"""IKPortal icerik / profil / calisan kayitlari senaryosu: gercek kullanicilarla, Edge uzerinden UI'dan.
A) menuler, ana sayfa ve uygulama basligi (rol bazli)
B) ik1 uc duyuru yayinlar: Uretim'e zorunlu, herkese, yalniz IK birimine (dogrulama mesaji dahil)
C) calisan1 ana sayfada / Duyurular'da zorunlu duyuruyu gorur, okur; hedef disi duyuruyu goremez (arayuz + sunucu)
D) ik1 okuma durumunda calisan1 'Okudu'
E) yonetici1 Ekibim -> Kemal detayi; IBAN/adres gelmez (sunucu yaniti)
F) ik1 gorev tanimi + yeni versiyon -> calisan1 Profilim'de guncel surum; yonetici adi gorunur
G) ik1 hareket ekler (Terfi) -> calisan1 Profilim'de; Cikis hareketi calisani pasif yapar
H) mobil gorunum
"""
import json, os, re, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "izin"))
from ortak import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "deployment", "web", "dist", "pages")
SONUC = []


def kontrol(ad, kosul, detay=""):
    SONUC.append((ad, bool(kosul)))
    print(("PASS " if kosul else "FAIL ") + ad + (f"  [{detay}]" if detay else ""), flush=True)


def ekran2(page, ad):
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


def satir_var(page, grid, metin, sure=10000):
    try:
        satirlar(page, grid).filter(has_text=metin).first.wait_for(timeout=sure)
        return True
    except Exception:
        return False


def menu_ac(page, grup):
    page.locator(".mx-navigationtree, .navbar, .region-sidebar").first.get_by_text(grup, exact=True).click()
    page.wait_for_timeout(400)


def deger(page, widget):
    """Salt okunur alanin degeri (Text stilinde metin, kontrol stilinde input)."""
    kutu = page.locator(f".mx-name-{widget} input, .mx-name-{widget} textarea")
    if kutu.count():
        return kutu.first.input_value().strip()
    return page.locator(f".mx-name-{widget}").inner_text().split("\n")[-1].strip()


def grid_op(sayfa, grid):
    js = open(os.path.join(DIST, sayfa + ".js"), encoding="utf-8").read()
    return re.search(re.escape(sayfa.split(".")[1] + "." + grid) + r'".{0,160}?operationId:"([^"]+)"', js).group(1)


def tekrar_gonder(page, op, sayfa_url):
    token = {}
    page.on("request", lambda r: "/xas/" in r.url and r.headers.get("x-csrf-token") and token.setdefault("t", r.headers["x-csrf-token"]))
    git(page, sayfa_url)
    body = {"action": "runtimeOperation", "operationId": op, "params": {},
            "options": {"offset": 0, "amount": 100, "sort": [], "wantCount": True, "extraXpath": ""},
            "changes": {}, "objects": []}
    r = page.evaluate("""async ([body, token]) => {
        const r = await fetch('/xas/', {method: 'POST', credentials: 'same-origin',
            headers: {'Content-Type': 'application/json', 'X-Csrf-Token': token}, body: JSON.stringify(body)});
        return {status: r.status, text: await r.text()};
    }""", [body, token.get("t", "")])
    j = json.loads(r["text"])
    return r["status"], (j.get("objects") or []) + (j.get("partialObjects") or [])


def duyuru_yayinla(ik, baslik, kategori, icerik, zorunlu=False, birim=None):
    git(ik, "duyuru-yonetimi")
    ik.locator(".mx-name-btnDuyuruYeni").click()
    ik.wait_for_selector(".mx-name-tbDuyuruBaslik", timeout=15000)
    yaz(ik, "tbDuyuruBaslik", baslik)
    secim(ik, "cbDuyuruKategori", kategori)
    if zorunlu:
        ik.locator(".mx-name-chkDuyuruZorunlu input").check()
    if birim:
        secim(ik, "cbDuyuruBirim", birim, coklu=True)
    yaz(ik, "taDuyuruDuzenleIcerik", icerik, "textarea")
    ik.locator(".mx-name-btnDuyuruKaydet").click()
    return mesaj_kapat(ik)


with sync_playwright() as p:
    browser, ctx_i = tarayici(p)
    ik = giris(ctx_i, "ik1")
    calisan = giris(browser.new_context(viewport={"width": 1366, "height": 900}), "calisan1")
    yonetici = giris(browser.new_context(viewport={"width": 1366, "height": 900}), "yonetici1")

    # ---------- A) Menuler, ana sayfa, baslik ----------
    m_c, m_y, m_i = menu_metni(calisan), menu_metni(yonetici), menu_metni(ik)
    kontrol("A: calisan1 menusu: Duyurular var; Ekibim ve Personel yonetimi yok",
            "Duyurular" in m_c and "Ekibim" not in m_c and "Personel ve içerik yönetimi" not in m_c, m_c.replace("\n", ", "))
    kontrol("A: yonetici1 menusu: Ekibim var, Personel yonetimi yok", "Ekibim" in m_y and "Personel ve içerik yönetimi" not in m_y)
    kontrol("A: ik1 menusu: Personel ve icerik yonetimi var", "Personel ve içerik yönetimi" in m_i, m_i.replace("\n", ", "))
    for k, pg in [("calisan1", calisan), ("yonetici1", yonetici), ("ik1", ik)]:
        pg.wait_for_selector(".mx-name-txtHosgeldin", timeout=15000)
    kontrol("A: girisle ana sayfa acilir: 'Hos geldiniz, Kemal'", "Hoş geldiniz, Kemal" in calisan.locator(".mx-name-txtHosgeldin").inner_text())
    kontrol("A: tarayici sekmesinde 'Karacam IK Portali'", "Karaçam İK Portalı" in calisan.title(), calisan.title())
    kontrol("A: calisan1 ana sayfasinda Yonetici/IK bolumu yok",
            calisan.locator(".mx-name-ctnYoneticiIsleri").count() == 0 and calisan.locator(".mx-name-ctnIKIsleri").count() == 0)
    kontrol("A: yonetici1 ana sayfasinda Yonetici bolumu var, IK yok",
            yonetici.locator(".mx-name-ctnYoneticiIsleri").count() == 1 and yonetici.locator(".mx-name-ctnIKIsleri").count() == 0)
    kontrol("A: ik1 ana sayfasinda IK bolumu var", ik.locator(".mx-name-ctnIKIsleri").count() == 1)
    ekran2(calisan, "a1_anasayfa_calisan")
    ekran2(ik, "a2_anasayfa_ik")

    # ---------- B) Duyurular ----------
    git(ik, "duyuru-yonetimi")
    ik.locator(".mx-name-btnDuyuruYeni").click()
    ik.wait_for_selector(".mx-name-tbDuyuruBaslik", timeout=15000)
    ik.locator(".mx-name-btnDuyuruKaydet").click()
    hata = ik.locator(".mx-name-tbDuyuruBaslik .alert, .mx-name-tbDuyuruBaslik .mx-validation-message").first
    hata.wait_for(timeout=10000)
    kontrol("B: bos baslik -> alan mesaji", "Başlığı yazınız" in hata.inner_text(), hata.inner_text())
    ik.locator(".mx-name-btnDuyuruVazgec").click()
    ik.wait_for_load_state("networkidle")
    m1 = duyuru_yayinla(ik, "İş güvenliği talimatı 2026", "Politika", "Üretim alanında baret ve iş ayakkabısı zorunludur.", zorunlu=True, birim="Üretim")
    m2 = duyuru_yayinla(ik, "Yemekhane menüsü", "Duyuru", "Kasım ayı yemek listesi yayınlandı.")
    m3 = duyuru_yayinla(ik, "İK ekibi toplantısı", "Duyuru", "Cuma 10:00, toplantı odası.", birim="İnsan Kaynakları")
    kontrol("B: uc duyuru kaydedildi", all("kaydedildi" in m for m in [m1, m2, m3]), " / ".join([m1, m2, m3]))
    git(ik, "duyuru-yonetimi")
    kontrol("B: ik1 yonetim listesinde 3 duyuru", satirlar(ik, "dgDuyuruYonetim").count() == 3)
    ekran2(ik, "b1_duyuru_yonetimi")

    # ---------- C) calisan1 okur ----------
    git(calisan, "anasayfa")
    kart = calisan.locator(".mx-name-txtKartDuyuru").inner_text().strip()
    kontrol("C: ana sayfada 'okumaniz gereken duyuru' = 1", kart == "1", kart)
    son = calisan.locator(".mx-name-lvSonDuyurular").inner_text()
    kontrol("C: son duyurularda Uretim ve herkese duyuru var, IK toplantisi yok",
            "İş güvenliği" in son and "Yemekhane" in son and "İK ekibi" not in son, son.replace("\n", " | "))
    git(calisan, "duyurular")
    okunacak = calisan.locator(".mx-name-lvOkunacak").inner_text()
    kontrol("C: Duyurular'da 'Okumaniz gereken' karti", "Okumanız gereken: İş güvenliği talimatı 2026" in okunacak, okunacak.replace("\n", " | "))
    kontrol("C: tum duyurular listesinde 2 satir (IK birimine ozel yok)", satirlar(calisan, "dgDuyurular").count() == 2)
    ekran2(calisan, "c1_duyurular")
    st, objs = tekrar_gonder(calisan, grid_op("Icerik.Duyurular", "dgDuyurular"), "duyurular")
    basliklar = sorted(o["attributes"]["Baslik"]["value"] for o in objs)
    kontrol("C: sunucu: duyuru gridinin istegi calisan1 ile IK toplantisini dondurmez", "İK ekibi toplantısı" not in basliklar and len(basliklar) == 2, f"HTTP {st}, {basliklar}")
    calisan.locator(".mx-name-ctnOkunacakKart").first.click()
    calisan.wait_for_selector(".mx-name-btnOkudum", timeout=15000)
    kontrol("C: detayda icerik ve 'Zorunlu okuma' etiketi",
            "baret" in calisan.locator(".mx-name-taDuyuruIcerik").inner_text() and calisan.locator(".mx-name-txtDuyuruZorunlu").count() == 1)
    ekran2(calisan, "c2_duyuru_detay")
    calisan.locator(".mx-name-btnOkudum").click()
    calisan.wait_for_selector(".mx-name-txtOkundu", timeout=10000)
    kontrol("C: 'Okudum' sonrasi okundu bilgisi, buton gizlendi",
            calisan.locator(".mx-name-txtOkundu").inner_text().startswith("Okundu:") and calisan.locator(".mx-name-btnOkudum").count() == 0)
    git(calisan, "anasayfa")
    kontrol("C: ana sayfa sayaci 0", calisan.locator(".mx-name-txtKartDuyuru").inner_text().strip() == "0")
    git(calisan, "duyurular")
    kontrol("C: 'Okumaniz gereken' listesi bos", calisan.locator(".mx-name-ctnOkunacakKart").count() == 0)

    # ---------- D) okuma durumu ----------
    git(ik, "duyuru-yonetimi")
    satirlar(ik, "dgDuyuruYonetim").filter(has_text="İş güvenliği").first.locator(".mx-name-lbDuyuruOkuma").click()
    ik.wait_for_selector(".mx-name-txtOkumaHedef", timeout=15000)
    satir_var(ik, "dgOkumaSatirlari", "KE0014")
    hedef = ik.locator(".mx-name-txtOkumaHedef").inner_text().strip()
    okuyan = ik.locator(".mx-name-txtOkumaOkuyan").inner_text().strip()
    kemal = satirlar(ik, "dgOkumaSatirlari").filter(has_text="KE0014").first.inner_text().replace("\n", " | ")
    diger = satirlar(ik, "dgOkumaSatirlari").filter(has_text="Okumadı").count()
    birimler = set(satirlar(ik, "dgOkumaSatirlari").nth(i).inner_text().split("\n")[2] for i in range(satirlar(ik, "dgOkumaSatirlari").count()))
    kontrol("D: okuyan 1; Kemal 'Okudu'", okuyan == "1" and "Okudu" in kemal and "Okumadı" not in kemal, f"hedef {hedef}, okuyan {okuyan}: {kemal}")
    kontrol("D: hedef kitle yalniz Uretim birimi", birimler == {"Üretim"}, str(birimler))
    ekran2(ik, "d1_okuma_durumu")

    # ---------- E) Ekibim ----------
    git(yonetici, "ekibim")
    satir_var(yonetici, "dgEkibim", "Kemal")
    ekip = sorted(satirlar(yonetici, "dgEkibim").nth(i).inner_text().split("\n")[1] for i in range(satirlar(yonetici, "dgEkibim").count()))
    kontrol("E: yonetici1 Ekibim: Kemal, Mustafa, Ibrahim", ekip == sorted(["Kemal", "Mustafa", "İbrahim"]), str(ekip))
    ekran2(yonetici, "e1_ekibim")
    satirlar(yonetici, "dgEkibim").filter(has_text="Kemal").first.locator(".mx-name-lbEkibimDetay").click()
    yonetici.wait_for_selector(".mx-name-tbDetayPozisyon", timeout=15000)
    kontrol("E: Kemal detayi: pozisyon ve yonetici", deger(yonetici, "tbDetayPozisyon") == "Ekstrüzyon Operatörü" and deger(yonetici, "tbDetayYonetici") == "Ali Yıldız",
            f"{deger(yonetici, 'tbDetayPozisyon')} / {deger(yonetici, 'tbDetayYonetici')}")
    kontrol("E: detay sayfasinda IBAN/adres alani yok", "IBAN" not in yonetici.locator(".mx-page").inner_text() and "Adres" not in yonetici.locator(".mx-page").inner_text())
    ekran2(yonetici, "e2_calisan_detay")
    st, objs = tekrar_gonder(yonetici, grid_op("IK_Temel.Ekibim", "dgEkibim"), "ekibim")
    alanlar = set().union(*[set(o["attributes"].keys()) for o in objs]) if objs else set()
    kontrol("E: sunucu: yonetici1'e ekibin IBAN/Adres/acil durum alanlari gonderilmez",
            len(objs) == 3 and not ({"IBAN", "Adres", "AcilDurumKisisi", "AcilDurumTelefon"} & alanlar), f"{len(objs)} kayit, alanlar: {sorted(alanlar)}")

    # ---------- F) Gorev tanimi ----------
    git(ik, "gorev-tanimlari")
    ik.locator(".mx-name-btnGorevYeni").click()
    ik.wait_for_selector(".mx-name-cbGorevPozisyon", timeout=15000)
    secim(ik, "cbGorevPozisyon", "Ekstrüzyon Operatörü")
    yaz(ik, "taGorevAmac", "Ekstrüzyon presini güvenli ve verimli çalıştırmak.", "textarea")
    yaz(ik, "taGorevSorumluluk", "Kalıp değişimi; vardiya raporu; iş güvenliği kuralları.", "textarea")
    ik.locator(".mx-name-btnGorevKaydet").click()
    m = mesaj_kapat(ik)
    kontrol("F: gorev tanimi kaydedildi", "kaydedildi" in m, m)
    git(calisan, "profilim")
    kontrol("F: calisan1 Profilim'de gorev tanimi (surum 1)",
            "Ekstrüzyon presini" in deger(calisan, "taProfilAmac") and "Sürüm 1" in calisan.locator(".mx-name-txtProfilGorevSurum").inner_text())
    kontrol("F: Profilim'de yoneticim Ali Yildiz", deger(calisan, "tbProfilYonetici") == "Ali Yıldız", deger(calisan, "tbProfilYonetici"))
    git(ik, "gorev-tanimlari")
    satir_var(ik, "dgGorevler", "Ekstrüzyon")
    satirlar(ik, "dgGorevler").filter(has_text="Ekstrüzyon").first.locator(".mx-name-lbGorevYeniVersiyon").click()
    ik.wait_for_selector(".mx-name-tbGorevVersiyon", timeout=15000)
    kontrol("F: yeni versiyon formu versiyon 2 ve kopyalanmis metinle acildi",
            ik.locator(".mx-name-tbGorevVersiyon input").input_value() == "2" and "Ekstrüzyon presini" in ik.locator(".mx-name-taGorevAmac textarea").input_value())
    yaz(ik, "taGorevAmac", "Ekstrüzyon presini güvenli, verimli ve kalite standartlarında çalıştırmak.", "textarea")
    ik.locator(".mx-name-btnGorevKaydet").click()
    mesaj_kapat(ik)
    git(calisan, "profilim")
    kontrol("F: calisan1 Profilim'de surum 2", "Sürüm 2" in calisan.locator(".mx-name-txtProfilGorevSurum").inner_text() and "kalite standartlarında" in deger(calisan, "taProfilAmac"))
    ekran2(calisan, "f1_profilim_gorev")

    # ---------- G) Hareketler ----------
    git(ik, "calisanlar")
    satir_var(ik, "dgCalisanlar", "KE0014")
    satirlar(ik, "dgCalisanlar").filter(has_text="KE0014").first.locator(".mx-name-lbCalisanDuzenle").click()
    ik.wait_for_selector(".mx-name-btnCalisanHareketYeni", timeout=15000)
    ik.locator(".mx-name-btnCalisanHareketYeni").click()
    ik.wait_for_selector(".mx-name-cbHareketTuru", timeout=15000)
    secim(ik, "cbHareketTuru", "Terfi")
    yaz(ik, "tbHareketEski", "Ekstrüzyon Operatörü")
    yaz(ik, "tbHareketYeni", "Kıdemli Ekstrüzyon Operatörü")
    ik.locator(".mx-name-btnHareketKaydet").click()
    ik.wait_for_load_state("networkidle")
    kontrol("G: hareket sayfa yenilenmeden listede", satir_var(ik, "dgDuzenleHareketler", "Terfi"))
    ekran2(ik, "g1_calisan_duzenle")
    git(calisan, "profilim")
    kontrol("G: calisan1 Profilim'de Terfi hareketi", satir_var(calisan, "dgProfilHareketler", "Kıdemli Ekstrüzyon Operatörü"))
    git(ik, "calisanlar")
    satirlar(ik, "dgCalisanlar").filter(has_text="KE0020").first.locator(".mx-name-lbCalisanDuzenle").click()
    ik.wait_for_selector(".mx-name-btnCalisanHareketYeni", timeout=15000)
    ik.locator(".mx-name-btnCalisanHareketYeni").click()
    ik.wait_for_selector(".mx-name-cbHareketTuru", timeout=15000)
    secim(ik, "cbHareketTuru", "Çıkış")
    yaz(ik, "taHareketAciklama", "İstifa", "textarea")
    ik.locator(".mx-name-btnHareketKaydet").click()
    m = mesaj_kapat(ik)
    kontrol("G: Cikis mesaji", "pasif" in m, m)
    kontrol("G: Aktif kutusu sayfada isaretsiz", not ik.locator(".mx-name-chkDuzenleAktif input").is_checked())
    git(ik, "calisanlar")
    s = satirlar(ik, "dgCalisanlar").filter(has_text="KE0020").first.inner_text().replace("\n", " | ")
    kontrol("G: Calisanlar listesinde KE0020 aktif degil", s.rstrip(" |").split(" | ")[-1] in ("No", "Hayır", "False"), s)

    # ---------- H) Mobil ----------
    ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    mob = giris(ctx_m, "yonetici1")
    for url in ["anasayfa", "duyurular", "ekibim", "profilim"]:
        git(mob, url)
        tasma = mob.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        kontrol(f"H: mobil (390px) {url} yatay tasma yok", tasma <= 1, f"tasma {tasma}px")
        ekran2(mob, "mobil_" + url)

    for pg in [ik, calisan, yonetici, mob]:
        cikis(pg)
    browser.close()

gec = sum(1 for _, k in SONUC if k)
print(f"\nToplam: {gec}/{len(SONUC)} kontrol gecti")
sys.exit(0 if gec == len(SONUC) else 1)
