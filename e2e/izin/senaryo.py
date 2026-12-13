"""IKPortal izin senaryosu: gercek kullanicilarla, Edge uzerinden UI'dan.
A) calisan1 3 gunluk yillik izin -> yonetici1 onayi -> bakiyede kullanilan 3
B) calisan1 ucretsiz izin -> yonetici1 onayi (IK'ya duser) -> ik1 onayi
C) dogrulama mesaji (bitis < baslangic), ret gerekcesi zorunlulugu ve ret
D) menuler ve calisan1'in baskasinin talebini gorememesi
E) belge gerektiren izin (Raporlu): belgesiz gonderilemez, belgeyle gider. Yasal izin: yoneticiyi atlar, dogrudan
   IK onayina duser; yonetici1 talebi bilgi listesinde gorur, onaylayamaz/reddedemez, belgeyi goremez (sunucu
   yanitlarinda da yok), yalnizca eklendigini gorur; ik1 indirir (denetim kaydi) ve onaylar. (Yillik izin: A.)
Tarihler bugune gore hesaplanir (gecmis tarihli talep reddedilir): yarindan sonraki is gunleri, ayni yil icinde.
Yil sonuna 3 haftadan az kala calistirilirsa A'nin bakiye kontrolu (bu yil) tutmaz; o zaman yeni yilda calistirin.
"""
import sys, re, os, datetime
from ortak import *

def _is_gunleri(adet):
    g, gunler = datetime.date.today() + datetime.timedelta(days=1), []
    while len(gunler) < adet:
        g += datetime.timedelta(days=1)
        if g.weekday() < 5:
            gunler.append(g)
    return [x.strftime("%d.%m.%Y") for x in gunler]

# A: 3 is gunu, B: 2, C: 1, D: 2, E: 2 (hafta ici; aralarinda hafta sonu olabilir, gun hesabi hafta sonunu saymaz)
G = _is_gunleri(10)

SONUC = []


def kontrol(ad, kosul, detay=""):
    SONUC.append((ad, bool(kosul)))
    print(("PASS " if kosul else "FAIL ") + ad + (f"  [{detay}]" if detay else ""))


def mesaj_kapat(page):
    """Mendix mesaj kutusunu (OK butonlu) bekle, metnini dondur, OK ile kapat."""
    ok = page.get_by_role("button", name=re.compile("^(OK|Tamam)$", re.I)).last
    ok.wait_for(timeout=15000)
    dlg = page.locator(".modal-dialog:has(button:text-is('Tamam')), .modal-dialog:has(button:text-is('OK'))").last
    metin = dlg.locator(".modal-body, .mx-dialog-body").first.inner_text().strip()
    ok.click()
    page.wait_for_load_state("networkidle")
    return metin


def tarih_gir(page, widget, tarih):
    inp = page.locator(f".mx-name-{widget} input").first
    inp.click()
    inp.fill(tarih)
    inp.press("Tab")


def talep_olustur(page, tur, bas, bit, aciklama, gonder=True):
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
    if gonder:
        page.locator(".mx-name-btnGonder").click()
    page.wait_for_load_state("networkidle")


def satir_durumu(page, grid, metin):
    satir = page.locator(f".mx-name-{grid} [role=row]").filter(has_text=metin).first
    return satir.inner_text().replace("\n", " | ")


def kart(page, ad):
    return page.locator(f".mx-name-{ad}").inner_text().strip()


with sync_playwright() as p:
    browser, ctx_c = tarayici(p)
    calisan = giris(ctx_c, "calisan1")
    ctx_y = browser.new_context(viewport={"width": 1366, "height": 900})
    yonetici = giris(ctx_y, "yonetici1")
    ctx_i = browser.new_context(viewport={"width": 1366, "height": 900})
    ik = giris(ctx_i, "ik1")

    # ---------- D) Menuler ----------
    m_c, m_y, m_i = menu_metni(calisan), menu_metni(yonetici), menu_metni(ik)
    kontrol("calisan1 menusu: Izinlerim var, Onay bekleyenler / Izin yonetimi yok",
            "İzinlerim" in m_c and "Onay bekleyenler" not in m_c and "İzin yönetimi" not in m_c, m_c.replace("\n", ", "))
    kontrol("yonetici1 menusu: Onay bekleyenler var, Izin yonetimi yok",
            "Onay bekleyenler" in m_y and "İzin yönetimi" not in m_y, m_y.replace("\n", ", "))
    kontrol("ik1 menusu: Onay bekleyenler ve Izin yonetimi var",
            "Onay bekleyenler" in m_i and "İzin yönetimi" in m_i, m_i.replace("\n", ", "))

    # ---------- C1) Dogrulama: bitis < baslangic ----------
    talep_olustur(calisan, "Yıllık İzin", G[2], G[0], "ters tarih")
    hata = calisan.locator(".mx-name-dpBitis .alert, .mx-name-dpBitis .mx-validation-message").first
    hata.wait_for(timeout=10000)
    kontrol("Bitis < baslangic: alan bazli Turkce mesaj", "Bitiş tarihi başlangıç tarihinden önce olamaz" in hata.inner_text(), hata.inner_text())
    ekran(calisan, "c1_dogrulama")
    calisan.locator(".mx-name-btnVazgec").click()
    calisan.wait_for_load_state("networkidle")

    # ---------- A) 3 gunluk yillik izin ----------
    talep_olustur(calisan, "Yıllık İzin", G[0], G[2], "A senaryosu")
    m = mesaj_kapat(calisan)
    kontrol("A: gonderim mesaji", "yöneticinizin onayına" in m, m)
    git(calisan, "izinlerim")
    s = satir_durumu(calisan, "dgTaleplerim", "Yıllık İzin")
    kontrol("A: calisan1 listesinde Bekliyor, 3 gun", "Bekliyor" in s and "| 3 |" in s, s)
    ekran(calisan, "a1_izinlerim_bekliyor")

    git(yonetici, "izin-onay")
    s = satir_durumu(yonetici, "dgEkip", "Güneş")
    kontrol("A: yonetici1 ekip listesinde Kemal Gunes talebi", "Kemal" in s, s)
    kontrol("A: yonetici1 IK bolumunu gormuyor", yonetici.locator(".mx-name-dgIK").count() == 0)
    ekran(yonetici, "a2_onay_bekleyenler_yonetici")
    yonetici.locator(".mx-name-dgEkip [role=row]").filter(has_text="Güneş").first.locator(".mx-name-lbEkipDetay").click()
    yonetici.wait_for_selector(".mx-name-btnYoneticiOnayla", timeout=15000)
    kontrol("A: detayda IK onayi butonu yok", yonetici.locator(".mx-name-btnIKOnayla").count() == 0)
    ekran(yonetici, "a3_detay_yonetici")
    yonetici.locator(".mx-name-btnYoneticiOnayla").click()
    m = mesaj_kapat(yonetici)
    kontrol("A: yonetici onay mesaji (IK'ya gitmeden)", m.strip().startswith("Talep onaylandı") and "İK" not in m, m)
    yonetici.wait_for_load_state("networkidle")
    kontrol("A: onaydan sonra Onayla butonu gizlendi", yonetici.locator(".mx-name-btnYoneticiOnayla").count() == 0)

    git(calisan, "izinlerim")
    s = satir_durumu(calisan, "dgTaleplerim", "Yıllık İzin")
    kontrol("A: calisan1 listesinde Onaylandi", "Onaylandı" in s, s)
    kontrol("A: bakiyede kullanilan 3", kart(calisan, "txtKullanilan") == "3 gün", kart(calisan, "txtKullanilan"))
    kontrol("A: kalan 17", kart(calisan, "txtKalan") == "17 gün", kart(calisan, "txtKalan"))
    ekran(calisan, "a4_izinlerim_onaylandi")

    # ---------- B) Ucretsiz izin: yonetici -> IK ----------
    talep_olustur(calisan, "Ücretsiz İzin", G[3], G[4], "B senaryosu")
    m = mesaj_kapat(calisan)
    kontrol("B: gonderim mesaji", "yöneticinizin onayına" in m, m)
    git(yonetici, "izin-onay")
    yonetici.locator(".mx-name-dgEkip [role=row]").filter(has_text="Ücretsiz").first.locator(".mx-name-lbEkipDetay").click()
    yonetici.wait_for_selector(".mx-name-btnYoneticiOnayla", timeout=15000)
    yonetici.locator(".mx-name-btnYoneticiOnayla").click()
    m = mesaj_kapat(yonetici)
    kontrol("B: yonetici onayi IK'ya iletildi", "İK onayına iletildi" in m, m)

    git(ik, "izin-onay")
    s = satir_durumu(ik, "dgIK", "Ücretsiz")
    kontrol("B: ik1 IK listesinde talep (Yonetici onayi: Ali)", "Kemal" in s and "Ali" in s, s)
    ekran(ik, "b1_onay_bekleyenler_ik")
    ik.locator(".mx-name-dgIK [role=row]").filter(has_text="Ücretsiz").first.locator(".mx-name-lbIKDetay").click()
    ik.wait_for_selector(".mx-name-btnIKOnayla", timeout=15000)
    kontrol("B: IK detayinda yonetici Onayla butonu yok", ik.locator(".mx-name-btnYoneticiOnayla").count() == 0)
    ekran(ik, "b2_detay_ik")
    ik.locator(".mx-name-btnIKOnayla").click()
    m = mesaj_kapat(ik)
    kontrol("B: IK onay mesaji", m.strip().startswith("Talep onaylandı"), m)

    git(calisan, "izinlerim")
    s = satir_durumu(calisan, "dgTaleplerim", "Ücretsiz")
    kontrol("B: calisan1 listesinde Onaylandi", "Onaylandı" in s, s)
    kontrol("B: ucretsiz izin yillik bakiyeyi etkilemedi (kullanilan 3)", kart(calisan, "txtKullanilan") == "3 gün", kart(calisan, "txtKullanilan"))

    # ---------- C2) Ret: gerekce zorunlu ----------
    talep_olustur(calisan, "Mazeret İzni", G[5], G[5], "C senaryosu")
    mesaj_kapat(calisan)
    git(yonetici, "izin-onay")
    yonetici.locator(".mx-name-dgEkip [role=row]").filter(has_text="Mazeret").first.locator(".mx-name-lbEkipDetay").click()
    yonetici.wait_for_selector(".mx-name-btnReddet", timeout=15000)
    yonetici.locator(".mx-name-btnReddet").click()
    yonetici.wait_for_selector(".mx-name-btnRetOnay", timeout=15000)
    yonetici.locator(".mx-name-btnRetOnay").click()
    hata = yonetici.locator(".mx-name-taRetGerekcesi .alert, .mx-name-taRetGerekcesi .mx-validation-message").first
    hata.wait_for(timeout=10000)
    kontrol("C: bos ret gerekcesi reddedildi", "Ret gerekçesini yazınız" in hata.inner_text(), hata.inner_text())
    ta = yonetici.locator(".mx-name-taRetGerekcesi textarea")
    ta.fill("Yoğun dönem, başka tarih seçiniz.")
    ta.press("Tab")
    yonetici.wait_for_load_state("networkidle")
    yonetici.locator(".mx-name-btnRetOnay").click()
    m = mesaj_kapat(yonetici)
    kontrol("C: ret mesaji", "reddedildi" in m, m)
    kontrol("C: detayda ret gerekcesi gorunuyor", "Yoğun dönem" in yonetici.locator(".mx-name-ctnRetGerekcesi").inner_text())
    ekran(yonetici, "c2_detay_reddedildi")
    git(calisan, "izinlerim")
    s = satir_durumu(calisan, "dgTaleplerim", "Mazeret")
    kontrol("C: calisan1 listesinde Reddedildi", "Reddedildi" in s, s)

    # ---------- D) calisan1 baskasinin talebini goremez ----------
    # yonetici1 (Ali Yildiz) kendi adina bir talep olusturur
    talep_olustur(yonetici, "Yıllık İzin", G[6], G[7], "Ali'nin talebi")
    m = mesaj_kapat(yonetici)
    git(calisan, "izinlerim")
    satirlar = calisan.locator(".mx-name-dgTaleplerim [role=row]").all_inner_texts()
    kontrol("D: calisan1 listesinde Ali'nin talebi yok (yalniz kendi 3 talebi)",
            not any("Ali'nin" in r or G[6] in r for r in satirlar) and len(satirlar) - 1 == 3,
            f"{len(satirlar) - 1} satir")
    # Sunucu tarafi: IK'ya ozel gridin veri istegini calisan1 oturumuyla tekrar gonder
    from sunucu_kontrol import ik_grid_op, tekrar_gonder, ozet
    st, adet, ac = ozet(tekrar_gonder(calisan, ik_grid_op()))
    print("  calisan1 -> IK grid istegi:", st, adet, ac)
    kontrol("D: calisan1, IK gridinin sunucu istegini gonderince baskasinin talebini alamaz",
            adet == 3 and set(ac) == {"KE0014"}, f"HTTP {st}, {adet} kayit, siciller {ac}")
    st, adet, ac = ozet(tekrar_gonder(ik, ik_grid_op()))
    kontrol("D: ayni istek ik1 ile tum 4 talebi dondurur (kontrol grubu)", adet == 4 and "KE0011" in ac, f"HTTP {st}, {adet} kayit, siciller {ac}")
    calisan.goto(BASE + "/p/tum-izin-talepleri")
    calisan.wait_for_load_state("networkidle")
    kontrol("D: calisan1 IK listesine (tum-izin-talepleri) giremez", calisan.locator(".mx-name-dgTum").count() == 0)
    ekran(calisan, "d1_tum_talepler_calisan")

    # ---------- Mobil gorunum ----------
    ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    mobil = giris(ctx_m, "calisan1")
    git(mobil, "izinlerim")
    ekran(mobil, "m1_izinlerim_mobil")
    yatay = mobil.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1")
    kontrol("Mobil (390px): Izinlerim yatay tasma yok", not yatay)
    kontrol("Mobil: tablo gizli, kart listesi gorunur (3 kart)",
            not mobil.locator(".mx-name-dgTaleplerim").is_visible() and mobil.locator(".mx-name-ctnTaleplerimMobilKart").count() == 3)
    mobil.locator(".mx-name-ctnTaleplerimMobilKart").first.click()
    mobil.wait_for_selector(".mx-name-txtDetayDurum", timeout=15000)
    ekran(mobil, "m2_detay_mobil")
    kontrol("Mobil: karta dokununca detay acilir", mobil.locator(".mx-name-txtDetayDurum").is_visible())
    git(calisan, "izinlerim")
    kontrol("Masaustu: kart listesi gizli, tablo gorunur",
            calisan.locator(".mx-name-dgTaleplerim").is_visible() and not calisan.locator(".mx-name-lvTaleplerimMobil").is_visible())
    cikis(mobil)
    ctx_m2 = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    mobil = giris(ctx_m2, "ik1")
    git(mobil, "izin-onay")
    ekran(mobil, "m3_onay_bekleyenler_ik_mobil")
    kontrol("Mobil ik1: onay bekleyenlerde yatay tasma yok",
            not mobil.evaluate("document.documentElement.scrollWidth > window.innerWidth + 1"))

    # ---------- E) Belge gerektiren izin (Raporlu) ----------
    belge_yolu = os.path.join(OUT, "rapor_e2e.pdf")
    with open(belge_yolu, "wb") as f:
        f.write(b"%PDF-1.4 1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj "
                b"trailer<</Root 1 0 R>> %%EOF")
    talep_olustur(calisan, "Raporlu İzin", G[8], G[9], "E senaryosu")
    hata = calisan.locator(".mx-name-cbTur .alert, .mx-name-cbTur .mx-validation-message").first
    hata.wait_for(timeout=10000)
    kontrol("E: Raporlu izin belgesiz gonderilemez", "belge eklemelisiniz" in hata.inner_text(), hata.inner_text())
    ekran(calisan, "e1_belgesiz")
    calisan.locator(".mx-name-btnTalepBelgeEkle").click()
    calisan.wait_for_selector(".mx-name-fmIzinBelge", timeout=15000)
    calisan.locator(".mx-name-fmIzinBelge input[type=file]").set_input_files(belge_yolu)
    calisan.wait_for_timeout(500)
    calisan.wait_for_load_state("networkidle")
    calisan.locator(".mx-name-btnIzinBelgeKaydet").click()
    calisan.wait_for_selector(".mx-name-txtTalepBelgeAd", timeout=15000)
    kontrol("E: eklenen belge talep formundaki listede", "rapor_e2e.pdf" in calisan.locator(".mx-name-lvTalepBelgeler").inner_text())
    ekran(calisan, "e2_belge_eklendi")
    calisan.locator(".mx-name-btnGonder").click()
    m = mesaj_kapat(calisan)
    kontrol("E: yasal izin dogrudan IK onayina gitti", "doğrudan İK onayına" in m and "yasal" in m, m)

    # yonetici1: onay listesinde yok; bilgi listesinde (IK onayinda) var; detayda karar butonu ve belge yok,
    # yalnizca kac belge eklendigi; sayfanin sunucu yanitlarinda dosya adi yok
    yanitlar = []
    yonetici.on("response", lambda r: "/xas/" in r.url and yanitlar.append(r))
    git(yonetici, "izin-onay")
    kontrol("E: yonetici1 onay listesinde raporlu talep yok",
            yonetici.locator(".mx-name-dgEkip [role=row]").filter(has_text="Raporlu").count() == 0)
    kart_ik = yonetici.locator(".mx-name-lvEkipIK .mx-name-ctnEkipIKKart").filter(has_text="Raporlu")
    kontrol("E: yonetici1 IK onayindaki talepler listesinde raporlu talep", kart_ik.count() == 1, str(kart_ik.count()))
    ekran(yonetici, "e3a_onay_bekleyenler_yonetici")
    kart_ik.first.click()
    yonetici.wait_for_selector(".mx-name-txtDetayBelgeYonetici", timeout=15000)
    yonetici.wait_for_load_state("networkidle")
    kontrol("E: yonetici1 detayda Onayla / Reddet yok",
            yonetici.locator(".mx-name-btnYoneticiOnayla").count() == 0 and yonetici.locator(".mx-name-btnReddet").count() == 0)
    nt = yonetici.locator(".mx-name-txtDetayBelgeYonetici").inner_text()
    kontrol("E: yonetici1 belgenin eklendigini gorur (1 belge, yalnizca IK)", "1 belge eklendi" in nt and "İK" in nt, nt)
    metinler = []
    for r in yanitlar:
        try:
            metinler.append(r.text())
        except Exception:
            pass
    kontrol("E: yonetici1 detayda belge goremez (liste yok)",
            yonetici.locator(".mx-name-txtDetayBelgeAd").count() == 0 and yonetici.locator(".mx-name-lvDetayBelgeler").count() == 0)
    kontrol("E: yonetici1'e giden sunucu yanitlarinda belge yok", not any("rapor_e2e" in t for t in metinler), f"{len(metinler)} yanit")
    ekran(yonetici, "e3_detay_yonetici_belgesiz")

    # calisan1 (sahibi) kendi detayinda belgeyi gorur
    git(calisan, "izinlerim")
    calisan.locator(".mx-name-dgTaleplerim [role=row]").filter(has_text="Raporlu").first.locator("[role=gridcell]").first.click()
    calisan.wait_for_selector(".mx-name-lvDetayBelgeler", timeout=15000)
    calisan.wait_for_load_state("networkidle")
    kontrol("E: calisan1 kendi detayinda belgeyi gorur", "rapor_e2e.pdf" in calisan.locator(".mx-name-lvDetayBelgeler").inner_text())

    # ik1: tum talepler -> detay -> indir -> denetim kaydi
    git(ik, "tum-izin-talepleri")
    ik.locator(".mx-name-dgTum [role=row]").filter(has_text="Raporlu").first.locator("[role=gridcell]").first.click()
    ik.wait_for_selector(".mx-name-btnDetayBelgeIndir", timeout=15000)
    with ik.expect_download(timeout=30000) as d:
        ik.locator(".mx-name-btnDetayBelgeIndir").first.click()
    dl = d.value
    yol = os.path.join(OUT, "indirilen_" + dl.suggested_filename)
    dl.save_as(yol)
    kontrol("E: ik1 belgeyi indirir", dl.suggested_filename == "rapor_e2e.pdf" and open(yol, "rb").read(5) == b"%PDF-", dl.suggested_filename)
    ekran(ik, "e4_detay_ik")
    ik.locator(".mx-name-btnIKOnayla").click()
    m = mesaj_kapat(ik)
    kontrol("E: ik1 raporlu izni onaylar", m.strip().startswith("Talep onaylandı"), m)
    git(ik, "denetim-kayitlari")
    ik.wait_for_selector(".mx-name-dgDenetim [role=gridcell]", timeout=15000)
    dn = ik.locator(".mx-name-dgDenetim").inner_text()
    kontrol("E: denetim kaydi 'İzin belgesi indirildi' (ik1, dosya adi)",
            "İzin belgesi indirildi" in dn and "rapor_e2e.pdf" in dn and "ik1" in dn)

    for pg in (calisan, yonetici, ik, mobil):
        cikis(pg)
    browser.close()

basarisiz = [a for a, ok in SONUC if not ok]
print(f"\n{len(SONUC) - len(basarisiz)}/{len(SONUC)} kontrol gecti")
sys.exit(1 if basarisiz else 0)
