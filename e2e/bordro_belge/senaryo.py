"""IKPortal bordro / belge / bilgi degisikligi senaryosu: gercek kullanicilarla, Edge uzerinden UI'dan.
A) ik1 bordro ZIP'i yukler (3 eslesen + gecersiz ad / sicil yok / PDF degil) -> sonuc ekrani
B) calisan1 kendi bordrosunu gorur, "Yeni" etiketi, indirir (etiket kalkar); baskasinin bordrosunu goremez
C) yonetici1 ekibinin bordrosunu goremez (yalniz kendi bordrosu); IK sayfalarina giremez
D) ayni donem ikinci yukleme eskisinin yerine gecer
E) belge talebi: calisan1 talep -> ik1 hazirla + dosya -> calisan1 indirir
F) ozluk belgesi: ik1 yukler (ozel nitelikli) -> calisan1 gorur ve indirir -> yonetici1 goremez
G) bilgi degisikligi: IBAN bicim hatasi; calisan1 telefon degisikligi -> ik1 onay -> Profilim'de yeni telefon
H) denetim kayitlari ve sunucu tarafi gizlilik (IK gridinin veri istegi calisan/yonetici oturumuyla)
"""
import io, json, os, re, sys, zipfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "izin"))
from ortak import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
os.makedirs(OUT, exist_ok=True)
DIST = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "deployment", "web", "dist", "pages")
SONUC = []


def kontrol(ad, kosul, detay=""):
    SONUC.append((ad, bool(kosul)))
    print(("PASS " if kosul else "FAIL ") + ad + (f"  [{detay}]" if detay else ""), flush=True)


def pdf(metin):
    """Tek sayfalik gecerli kucuk bir PDF."""
    akis = f"BT /F1 18 Tf 72 720 Td ({metin}) Tj ET".encode("latin-1")
    nesneler = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length " + str(len(akis)).encode() + b" >>\nstream\n" + akis + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    ofs = []
    for i, n in enumerate(nesneler, 1):
        ofs.append(out.tell())
        out.write(f"{i} 0 obj\n".encode() + n + b"\nendobj\n")
    xref = out.tell()
    out.write(f"xref\n0 {len(nesneler) + 1}\n0000000000 65535 f \n".encode())
    for o in ofs:
        out.write(f"{o:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(nesneler) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return out.getvalue()


def zip_yap(ad, dosyalar):
    yol = os.path.join(OUT, ad)
    with zipfile.ZipFile(yol, "w", zipfile.ZIP_DEFLATED) as z:
        for isim, icerik in dosyalar.items():
            z.writestr(isim, icerik)
    return yol


def mesaj_kapat(page):
    ok = page.get_by_role("button", name=re.compile("^(OK|Tamam)$", re.I)).last
    ok.wait_for(timeout=20000)
    dlg = page.locator(".modal-dialog:has(button:text-is('Tamam')), .modal-dialog:has(button:text-is('OK'))").last
    metin = dlg.locator(".modal-body, .mx-dialog-body").first.inner_text().strip()
    ok.click()
    page.wait_for_load_state("networkidle")
    return metin


def onayla(page, buton):
    page.locator(".modal-dialog").get_by_role("button", name=buton).last.click()
    page.wait_for_load_state("networkidle")


def secim(page, widget, secenek):
    # Kutunun ortasi, dogrulama mesaji varken mesaja denk gelir; dogrudan girdiye tikla.
    page.locator(f".mx-name-{widget} input.widget-combobox-input").click()
    page.get_by_role("option", name=secenek, exact=True).click()
    page.wait_for_load_state("networkidle")


def dosya_sec(page, widget, yol):
    page.locator(f".mx-name-{widget} input[type=file]").set_input_files(yol)
    page.wait_for_timeout(500)
    page.wait_for_load_state("networkidle")


def satirlar(page, grid):
    return page.locator(f".mx-name-{grid} [role=row]").filter(has=page.locator("[role=gridcell]"))


def satir_var(page, grid, metin, sure=10000):
    """Listede metni iceren satir belirene kadar bekle (yenileme sayfa yeniden yuklenmeden gelmeli)."""
    try:
        satirlar(page, grid).filter(has_text=metin).first.wait_for(timeout=sure)
        return True
    except Exception:
        return False


def sekme(page, baslik):
    page.locator(".mx-tabcontainer-tabs li, [role=tab]").filter(has_text=baslik).first.click()
    page.wait_for_load_state("networkidle")


def indir(page, locator):
    with page.expect_download(timeout=30000) as d:
        locator.click()
    dl = d.value
    yol = os.path.join(OUT, "indirilen_" + dl.suggested_filename)
    dl.save_as(yol)
    page.wait_for_timeout(1500)
    return dl.suggested_filename, open(yol, "rb").read()


# ---------- sunucu tarafi gizlilik ----------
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
    try:
        j = json.loads(r["text"])
    except Exception:
        return r["status"], None, [r["text"][:200]]
    objs = (j.get("objects") or []) + (j.get("partialObjects") or [])
    sicil = []
    for o in objs:
        for k, v in o.get("attributes", {}).items():
            if k.endswith("_Calisan") and isinstance(v, dict) and "attributes" in v:
                sicil.append(v["attributes"].get("SicilNo", {}).get("value"))
    return r["status"], j.get("count"), sorted(s for s in sicil if s)


with sync_playwright() as p:
    browser, ctx_i = tarayici(p)
    ik = giris(ctx_i, "ik1")
    ctx_c = browser.new_context(viewport={"width": 1366, "height": 900}, accept_downloads=True)
    calisan = giris(ctx_c, "calisan1")
    ctx_y = browser.new_context(viewport={"width": 1366, "height": 900}, accept_downloads=True)
    yonetici = giris(ctx_y, "yonetici1")

    # ---------- Menuler ----------
    m_c, m_y, m_i = menu_metni(calisan), menu_metni(yonetici), menu_metni(ik)
    kontrol("calisan1 menusu: Bordrolarim, Belgelerim, Profilim var; yonetim ve denetim yok",
            all(x in m_c for x in ["Bordrolarım", "Belgelerim", "Profilim"]) and "Bordro ve belge yönetimi" not in m_c and "Denetim" not in m_c,
            m_c.replace("\n", ", "))
    kontrol("yonetici1 menusu: Bordro ve belge yonetimi yok", "Bordro ve belge yönetimi" not in m_y and "Denetim" not in m_y)
    kontrol("ik1 menusu: Bordro ve belge yonetimi ve Denetim kayitlari var",
            "Bordro ve belge yönetimi" in m_i and "Denetim kayıtları" in m_i, m_i.replace("\n", ", "))
    ik.locator(".mx-navigationtree, .navbar, .region-sidebar").first.get_by_text("Bordro ve belge yönetimi").click()
    ik.wait_for_timeout(500)
    alt = menu_metni(ik)
    kontrol("ik1 yonetim grubu: 5 oge",
            all(x in alt for x in ["Bordro yükle", "Bordrolar", "Belge talepleri", "Özlük belgeleri", "Bilgi değişikliği talepleri"]),
            alt.replace("\n", ", "))

    # ---------- A) Toplu bordro yukleme ----------
    zip1 = zip_yap("bordro_2026_10.zip", {
        "KE0014_2026_10.pdf": pdf("Bordro KE0014 Ekim 2026 - Kemal Gunes"),
        "Ekim/KE0011_2026_10.pdf": pdf("Bordro KE0011 Ekim 2026 - Ali Yildiz"),
        "KE0013_2026_10.PDF": pdf("Bordro KE0013 Ekim 2026 - Mustafa Polat"),
        "KE0014_2026_13.pdf": pdf("gecersiz ay"),
        "YOK9999_2026_10.pdf": pdf("olmayan sicil"),
        "aciklama.txt": b"bordro dosyalari",
        "__MACOSX/._KE0014_2026_10.pdf": b"x",
    })
    ik.locator(".mx-navigationtree, .navbar, .region-sidebar").first.get_by_text("Bordro yükle").click()
    ik.wait_for_selector(".mx-name-fmZip", timeout=20000)
    # Daraltilmis kenar cubugunda mikroflow cagiran menu ogesinden sonra alt menu acik kaliyor; sayfaya tiklayip kapat.
    ik.locator(".mx-name-ctnYukleBilgi").click(position={"x": 700, "y": 20})
    ik.wait_for_timeout(400)
    ekran(ik, "a1_bordro_yukle")
    dosya_sec(ik, "fmZip", zip1)
    ik.locator(".mx-name-btnYukle").click()
    ik.wait_for_selector(".mx-name-txtSonucEslesen", timeout=60000)
    ik.wait_for_load_state("networkidle")
    es, deg, eslm, top = (ik.locator(f".mx-name-{w}").inner_text().strip() for w in
                          ["txtSonucEslesen", "txtSonucDegisen", "txtSonucEslesmeyen", "txtSonucToplam"])
    kontrol("A: sonuc 6 dosya (__MACOSX atlandi), 3 eslesen, 0 degisen, 3 eslesmeyen",
            (top, es, deg, eslm) == ("6", "3", "0", "3"), f"toplam {top}, eslesen {es}, degisen {deg}, eslesmeyen {eslm}")
    satir_var(ik, "dgHatalar", "aciklama.txt")
    hatalar = satirlar(ik, "dgHatalar")
    metin = " / ".join(hatalar.nth(i).inner_text().replace("\n", " | ") for i in range(hatalar.count()))
    kontrol("A: eslesmeyenler ve nedenleri",
            "KE0014_2026_13.pdf | Geçersiz dosya adı" in metin and "YOK9999_2026_10.pdf | Sicil bulunamadı" in metin
            and "aciklama.txt | PDF değil" in metin, metin)
    ekran(ik, "a2_yukleme_sonucu")

    git(ik, "bordrolar")
    n_ik = satirlar(ik, "dgBordrolar").count()
    kontrol("A: ik1 Bordrolar listesinde 3 bordro", n_ik == 3, f"{n_ik} satir")
    ekran(ik, "a3_bordrolar_ik")

    # ---------- B) calisan1 kendi bordrosu ----------
    git(calisan, "bordrolarim")
    rows = satirlar(calisan, "dgBordrolarim")
    s = rows.first.inner_text().replace("\n", " | ") if rows.count() else ""
    kontrol("B: calisan1 yalniz kendi 1 bordrosunu goruyor, 'Ekim 2026' + Yeni", rows.count() == 1 and "Ekim 2026" in s and "Yeni" in s, f"{rows.count()} satir: {s}")
    ekran(calisan, "b1_bordrolarim_yeni")
    ad, icerik = indir(calisan, rows.first.locator(".mx-name-btnBordroIndir"))
    kontrol("B: indirilen dosya KE0014_2026_10.pdf ve Kemal'in PDF'i", ad == "KE0014_2026_10.pdf" and icerik.startswith(b"%PDF") and b"KE0014" in icerik, ad)
    git(calisan, "bordrolarim")
    s = satirlar(calisan, "dgBordrolarim").first.inner_text()
    kontrol("B: indirdikten sonra 'Yeni' etiketi kalkti", "Yeni" not in s, s.replace("\n", " | "))
    ekran(calisan, "b2_bordrolarim_indirildi")
    calisan.goto(BASE + "/p/bordrolar")
    calisan.wait_for_load_state("networkidle")
    kontrol("B: calisan1 IK Bordrolar sayfasina giremez", calisan.locator(".mx-name-dgBordrolar").count() == 0)

    # ---------- C) yonetici1 ----------
    git(yonetici, "bordrolarim")
    rows = satirlar(yonetici, "dgBordrolarim")
    kontrol("C: yonetici1 yalniz kendi bordrosunu goruyor (ekibi Kemal/Mustafa degil)", rows.count() == 1, f"{rows.count()} satir")
    ad_y, icerik_y = indir(yonetici, rows.first.locator(".mx-name-btnBordroIndir"))
    kontrol("C: yonetici1'in indirdigi kendi bordrosu (KE0011)", ad_y == "KE0011_2026_10.pdf" and b"KE0011" in icerik_y, ad_y)

    op = grid_op("Bordro.Bordro_Overview", "dgBordrolar")
    for k, pg, beklenen in [("calisan1", calisan, ["KE0014"]), ("yonetici1", yonetici, ["KE0011"])]:
        st, cnt, sic = tekrar_gonder(pg, op, "bordrolarim")
        kontrol(f"C: {k}, IK bordro gridinin sunucu istegiyle yalniz kendi bordrosunu alir", sic == beklenen, f"HTTP {st}, {cnt} kayit, {sic}")
    st, cnt, sic = tekrar_gonder(ik, op, "bordrolar")
    kontrol("C: ayni istek ik1 ile 3 bordro (kontrol grubu)", cnt == 3, f"HTTP {st}, {cnt} kayit, {sic}")

    # ---------- D) ayni donem yeniden yukleme ----------
    zip2 = zip_yap("bordro_2026_10_duzeltme.zip", {"KE0014_2026_10.pdf": pdf("Bordro KE0014 Ekim 2026 - DUZELTILMIS")})
    git(ik, "bordrolar")
    ik.locator(".mx-name-btnOverviewYukle").click()
    ik.wait_for_selector(".mx-name-fmZip", timeout=20000)
    dosya_sec(ik, "fmZip", zip2)
    ik.locator(".mx-name-btnYukle").click()
    ik.wait_for_selector(".mx-name-txtSonucDegisen", timeout=60000)
    kontrol("D: ikinci yukleme 1 eslesen, 1 eskisinin yerine gecti",
            ik.locator(".mx-name-txtSonucEslesen").inner_text().strip() == "1" and ik.locator(".mx-name-txtSonucDegisen").inner_text().strip() == "1")
    git(calisan, "bordrolarim")
    rows = satirlar(calisan, "dgBordrolarim")
    s = rows.first.inner_text()
    kontrol("D: calisan1'de yine tek Ekim 2026 bordrosu, yeniden 'Yeni'", rows.count() == 1 and "Yeni" in s, f"{rows.count()} satir: {s.replace(chr(10), ' | ')}")
    ad, icerik = indir(calisan, rows.first.locator(".mx-name-btnBordroIndir"))
    kontrol("D: indirilen dosya duzeltilmis surum", b"DUZELTILMIS" in icerik, ad)

    # ---------- E) Belge talebi ----------
    git(calisan, "belgelerim")
    calisan.locator(".mx-name-btnBelgeYeni").click()
    calisan.wait_for_selector(".mx-name-cbBelgeTuru", timeout=15000)
    calisan.locator(".mx-name-btnTalepGonder").click()
    hata = calisan.locator(".mx-name-cbBelgeTuru .alert, .mx-name-cbBelgeTuru .mx-validation-message").first
    hata.wait_for(timeout=10000)
    kontrol("E: tur secilmeden gonderim -> alan mesaji", "Belge türünü seçiniz" in hata.inner_text(), hata.inner_text())
    secim(calisan, "cbBelgeTuru", "Çalışma Belgesi")
    calisan.locator(".mx-name-taBelgeAciklama textarea").fill("Banka kredisi başvurusu için")
    calisan.locator(".mx-name-taBelgeAciklama textarea").press("Tab")
    calisan.wait_for_load_state("networkidle")
    calisan.locator(".mx-name-btnTalepGonder").click()
    m = mesaj_kapat(calisan)
    kontrol("E: talep mesaji", "İK'ya iletildi" in m, m)
    git(calisan, "belgelerim")
    s = satirlar(calisan, "dgBelgeTaleplerim").first.inner_text().replace("\n", " | ")
    kontrol("E: calisan1 listesinde Calisma Belgesi / Bekliyor, Indir yok",
            "Çalışma Belgesi" in s and "Bekliyor" in s and calisan.locator(".mx-name-dgBelgeTaleplerim .mx-name-btnBelgeIndir").count() == 0, s)
    ekran(calisan, "e1_belgelerim_bekliyor")

    git(ik, "belge-talepleri")
    satir = satirlar(ik, "dgBekleyen").filter(has_text="KE0014").first
    kontrol("E: ik1 Bekleyen sekmesinde talep", "Çalışma Belgesi" in satir.inner_text())
    satir.locator(".mx-name-btnBekleyenHazirla").click()
    ik.wait_for_selector(".mx-name-fmHazirBelge", timeout=15000)
    ik.locator(".mx-name-btnHazirlaKaydet").click()
    m = mesaj_kapat(ik)
    kontrol("E: dosyasiz hazirla reddedildi", "dosyasını seçiniz" in m, m)
    belge_yol = os.path.join(OUT, "Calisma_Belgesi_KE0014.pdf")
    open(belge_yol, "wb").write(pdf("Calisma Belgesi - Kemal Gunes"))
    dosya_sec(ik, "fmHazirBelge", belge_yol)
    ik.locator(".mx-name-btnHazirlaKaydet").click()
    m = mesaj_kapat(ik)
    kontrol("E: hazirlandi mesaji", "Belge hazırlandı" in m, m)
    sekme(ik, "Hazırlanan")
    kontrol("E: talep sayfa yenilenmeden Hazirlanan sekmesine gecti", satir_var(ik, "dgHazirlanan", "KE0014"))
    kontrol("E: ve Bekleyen listesinden cikti", satirlar(ik, "dgBekleyen").filter(has_text="KE0014").count() == 0)
    ekran(ik, "e2_belge_talepleri_ik")

    git(calisan, "belgelerim")
    rows = satirlar(calisan, "dgBelgeTaleplerim")
    s = rows.first.inner_text().replace("\n", " | ")
    kontrol("E: calisan1'de Hazirlandi + Indir", "Hazırlandı" in s and rows.first.locator(".mx-name-btnBelgeIndir").count() == 1, s)
    ad, icerik = indir(calisan, rows.first.locator(".mx-name-btnBelgeIndir"))
    kontrol("E: calisan1 hazir belgeyi indirdi", ad == "Calisma_Belgesi_KE0014.pdf" and b"Calisma Belgesi" in icerik, ad)
    ekran(calisan, "e3_belgelerim_hazir")

    # ---------- F) Ozluk belgesi ----------
    git(ik, "ozluk-belgeleri")
    satirlar(ik, "dgOzlukCalisanlar").filter(has_text="KE0014").first.locator(".mx-name-lbOzlukBelgeler").click()
    ik.wait_for_selector(".mx-name-btnOzlukYeni", timeout=15000)
    ik.locator(".mx-name-btnOzlukYeni").click()
    ik.wait_for_selector(".mx-name-fmOzluk", timeout=15000)
    secim(ik, "cbOzlukTur", "Sağlık Raporu")
    ik.locator(".mx-name-chkOzlukOzel input").check()
    ozluk_yol = os.path.join(OUT, "Saglik_Raporu_KE0014.pdf")
    open(ozluk_yol, "wb").write(pdf("Saglik raporu - Kemal Gunes"))
    dosya_sec(ik, "fmOzluk", ozluk_yol)
    ik.locator(".mx-name-btnOzlukKaydet").click()
    m = mesaj_kapat(ik)
    kontrol("F: ozluk belgesi kaydedildi", "kaydedildi" in m, m)
    kontrol("F: yeni belge sayfa yenilenmeden ik1 listesinde", satir_var(ik, "dgOzlukCalisan", "Saglik_Raporu_KE0014.pdf"))
    ekran(ik, "f1_ozluk_ik")

    git(calisan, "belgelerim")
    sekme(calisan, "Özlük belgelerim")
    rows = satirlar(calisan, "dgOzlukBelgelerim")
    s = rows.first.inner_text().replace("\n", " | ") if rows.count() else ""
    kontrol("F: calisan1 ozluk belgesini goruyor (Ozel nitelikli etiketi)", rows.count() == 1 and "Sağlık Raporu" in s and "Özel nitelikli" in s, s)
    ad, icerik = indir(calisan, rows.first.locator(".mx-name-btnOzlukIndir"))
    kontrol("F: calisan1 ozluk belgesini indirdi", ad == "Saglik_Raporu_KE0014.pdf", ad)
    ekran(calisan, "f2_ozluk_calisan")

    git(yonetici, "belgelerim")
    sekme(yonetici, "Özlük belgelerim")
    kontrol("F: yonetici1 ekibinin ozluk belgesini gormuyor (0 satir)", satirlar(yonetici, "dgOzlukBelgelerim").count() == 0)
    kontrol("F: yonetici1 ekibinin belge talebini gormuyor (0 satir)", (sekme(yonetici, "Belge taleplerim") or True) and satirlar(yonetici, "dgBelgeTaleplerim").count() == 0)
    op_b = grid_op("Belge.Belge_TalepYonetimi", "dgTumBelgeTalepleri")
    st, cnt, sic = tekrar_gonder(yonetici, op_b, "belgelerim")
    kontrol("F: yonetici1, IK belge talebi gridinin sunucu istegiyle 0 kayit alir", cnt == 0, f"HTTP {st}, {cnt} kayit, {sic}")

    # ---------- G) Bilgi degisikligi ----------
    git(calisan, "profilim")
    eski_tel = calisan.locator(".mx-name-tbProfilTelefon").inner_text().split("\n")[-1].strip()
    calisan.locator(".mx-name-btnProfilDegisiklik").click()
    calisan.wait_for_selector(".mx-name-cbBilgiAlan", timeout=15000)
    secim(calisan, "cbBilgiAlan", "IBAN")
    calisan.locator(".mx-name-taBilgiYeni textarea").fill("TR12 0006 4000")
    calisan.locator(".mx-name-taBilgiYeni textarea").press("Tab")
    calisan.wait_for_load_state("networkidle")
    calisan.locator(".mx-name-btnBilgiGonder").click()
    hata = calisan.locator(".mx-name-taBilgiYeni .alert, .mx-name-taBilgiYeni .mx-validation-message").first
    hata.wait_for(timeout=10000)
    kontrol("G: kisa IBAN -> bicim mesaji", "24 rakam" in hata.inner_text(), hata.inner_text())
    secim(calisan, "cbBilgiAlan", "Telefon")
    calisan.wait_for_timeout(800)
    kutu = calisan.locator(".mx-name-tbBilgiEski input")
    mevcut = (kutu.input_value() if kutu.count() else calisan.locator(".mx-name-tbBilgiEski").inner_text().split("\n")[-1]).strip()
    ekran(calisan, "g0_bilgi_degisikligi_popup")
    kontrol("G: Telefon secilince mevcut deger otomatik doldu", mevcut == eski_tel and mevcut != "", f"mevcut '{mevcut}', profil '{eski_tel}'")
    calisan.locator(".mx-name-taBilgiYeni textarea").fill("0532 999 88 77")
    calisan.locator(".mx-name-taBilgiYeni textarea").press("Tab")
    calisan.wait_for_load_state("networkidle")
    calisan.locator(".mx-name-btnBilgiGonder").click()
    m = mesaj_kapat(calisan)
    kontrol("G: talep gonderildi", "İK onayına" in m, m)
    git(calisan, "profilim")
    s = satirlar(calisan, "dgProfilTalepler").first.inner_text().replace("\n", " | ")
    kontrol("G: Profilim'de talep Bekliyor", "Telefon" in s and "Bekliyor" in s, s)
    ekran(calisan, "g1_profilim_bekliyor")

    git(ik, "bilgi-degisikligi-talepleri")
    satir = satirlar(ik, "dgBilgiBekleyen").filter(has_text="KE0014").first
    s = satir.inner_text().replace("\n", " | ")
    kontrol("G: ik1 bekleyenlerde eski ve yeni deger", eski_tel in s and "0532 999 88 77" in s, s)
    ekran(ik, "g2_bilgi_degisikligi_ik")
    satir.locator(".mx-name-btnBilgiOnayla").click()
    onayla(ik, "Onayla")
    m = mesaj_kapat(ik)
    kontrol("G: onay mesaji", "çalışan kaydına işlendi" in m, m)

    git(calisan, "profilim")
    yeni_tel = calisan.locator(".mx-name-tbProfilTelefon").inner_text().split("\n")[-1].strip()
    kontrol("G: Profilim'de yeni telefon", yeni_tel == "0532 999 88 77", yeni_tel)
    s = satirlar(calisan, "dgProfilTalepler").first.inner_text().replace("\n", " | ")
    kontrol("G: talep Onaylandi", "Onaylandı" in s, s)
    ekran(calisan, "g3_profilim_onaylandi")

    # ---------- H) Denetim kayitlari ----------
    git(ik, "denetim-kayitlari")
    ik.wait_for_selector(".mx-name-dgDenetim [role=gridcell]", timeout=15000)
    dn = ik.locator(".mx-name-dgDenetim").inner_text()
    for islem in ["Bordro toplu yüklendi", "Bordro indirildi", "Belge talebi hazırlandı", "Hazır belge indirildi",
                  "Özlük belgesi yüklendi", "Özlük belgesi indirildi", "Bilgi değişikliği onaylandı"]:
        kontrol(f"H: denetim kaydi '{islem}'", islem in dn)
    kontrol("H: bordro indirme kaydinda kullanici calisan1", re.search(r"calisan1\s*\|?\s*Bordro indirildi", dn.replace("\n", " | ").replace("\t", " | ")) is not None or "calisan1" in dn)
    ekran(ik, "h1_denetim_kayitlari")
    calisan.goto(BASE + "/p/denetim-kayitlari")
    calisan.wait_for_load_state("networkidle")
    kontrol("H: calisan1 denetim kayitlarina giremez", calisan.locator(".mx-name-dgDenetim").count() == 0)

    # ---------- Mobil ----------
    ctx_m = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    mob = giris(ctx_m, "calisan1")
    for url, kart in [("bordrolarim", "ctnBordroMobilKart"), ("belgelerim", "ctnBelgeMobilKart")]:
        git(mob, url)
        tasma = mob.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
        kontrol(f"Mobil (390px): {url} yatay tasma yok, kart listesi gorunur", tasma <= 1 and mob.locator(f".mx-name-{kart}").first.is_visible(), f"tasma {tasma}px")
        ekran(mob, "mobil_" + url)
    git(mob, "profilim")
    tasma = mob.evaluate("() => document.documentElement.scrollWidth - document.documentElement.clientWidth")
    kontrol("Mobil: profilim yatay tasma yok", tasma <= 1, f"tasma {tasma}px")
    ekran(mob, "mobil_profilim")

    for pg in [ik, calisan, yonetici, mob]:
        cikis(pg)
    browser.close()

gec = sum(1 for _, k in SONUC if k)
print(f"\nToplam: {gec}/{len(SONUC)} kontrol gecti")
sys.exit(0 if gec == len(SONUC) else 1)
