"""Vitrin: tek bir hikaye videosu (LinkedIn / sunum icin) - raporlu izin talepten onaya, uc rol.

calisan1 raporlu izin ister -> belgesiz gonderemez -> rapor ekler, gonderir -> yasal izin oldugu icin talep yoneticiyi
atlayip dogrudan IK'ya gider -> yonetici1 talebi gorur ama karar veremez, raporu goremez (KVKK), yalnizca eklendigini
gorur -> ik1 raporu gorur, onaylar -> izin ekip takviminde.
Ekranin altinda Turkce aciklama yazisi, tiklanan oge kisa sure vurgulanir.

Cikti: docs/video/hikaye.mp4 (git'e girmez) ve docs/ekran/izin_belge.gif (README).
Gereken: temiz DB + vitrin verisi:
  rm -rf deployment/data/database/hsqldb
  ./mxcli.exe run --local --db-type hsqldb --constant Ortak.VitrinVeriYukle=true --detach -p IKPortal.mpr
  PYTHONIOENCODING=utf-8 .venv-e2e/Scripts/python e2e/vitrin/hikaye_video.py
ffmpeg PATH'te olmali.
"""
import os, sys, re, shutil, subprocess, datetime
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "izin"))
from ortak import BASE, SIFRE
from playwright.sync_api import sync_playwright

KOK = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
VIDEO = os.path.join(KOK, "docs", "video")
GECICI = os.path.join(VIDEO, "_gecici_hikaye")
GIF = os.path.join(KOK, "docs", "ekran", "izin_belge.gif")
OUT = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(GECICI, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
W, H = 1280, 720

# Kapanis kartindaki satirlar (GitHub linki belli olunca eklenebilir)
KAPANIS = ["Mendix 11 · 6 modül · 4 rol", "89 otomatik microflow testi · Playwright uçtan uca senaryolar",
           "Yetki sunucuda: XPath erişim kuralları"]


def is_gunu(baslangic, kac):
    gunler, g = [], baslangic
    while len(gunler) < kac:
        g += datetime.timedelta(days=1)
        if g.weekday() < 5:
            gunler.append(g)
    return gunler


BAS, BIT = is_gunu(datetime.date.today(), 2)
fmt = lambda d: d.strftime("%d.%m.%Y")

KART_CSS = """<style>body{margin:0;height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;
background:linear-gradient(135deg,#0b3d91,#0595db);color:#fff;font-family:'Segoe UI',sans-serif;text-align:center}
h1{font-size:54px;margin:0 0 18px}h2{font-size:30px;font-weight:400;margin:0 0 10px;opacity:.95}
p{font-size:24px;margin:6px;opacity:.9}</style>"""


def kart(page, baslik, satirlar, ms):
    icerik = f"<h1>{baslik}</h1>" + "".join(f"<p>{s}</p>" for s in satirlar)
    page.set_content(f"<html><head><meta charset='utf-8'>{KART_CSS}</head><body>{icerik}</body></html>")
    page.wait_for_timeout(ms)


def yazi(page, metin, ms=0):
    page.evaluate("""(m) => {
        let d = document.getElementById('vitrin-altyazi');
        if (!d) { d = document.createElement('div'); d.id = 'vitrin-altyazi';
            d.style.cssText = 'position:fixed;left:50%;bottom:28px;transform:translateX(-50%);z-index:2147483647;' +
              'background:rgba(15,23,42,.88);color:#fff;font:600 24px "Segoe UI",sans-serif;padding:14px 26px;' +
              'border-radius:12px;max-width:86%;text-align:center;box-shadow:0 6px 24px rgba(0,0,0,.35);pointer-events:none';
            document.body.appendChild(d); }
        d.textContent = m; }""", metin)
    if ms:
        page.wait_for_timeout(ms)


def vurgula(page, loc, ms=700):
    loc.scroll_into_view_if_needed()
    loc.evaluate("""(e) => { e.dataset.eskiStil = e.style.cssText;
        e.style.outline = '4px solid #f59e0b'; e.style.outlineOffset = '3px'; e.style.borderRadius = '6px'; }""")
    page.wait_for_timeout(ms)
    loc.evaluate("(e) => { e.style.cssText = e.dataset.eskiStil || ''; }")


def tikla(page, loc, ms=700):
    vurgula(page, loc, ms)
    loc.click()
    page.wait_for_load_state("networkidle")


def git(page, url):
    page.goto(BASE + "/p/" + url)
    page.wait_for_selector(".mx-page", timeout=30000)
    page.wait_for_load_state("networkidle")


def giris(page, kullanici, rol):
    page.goto(BASE + "/login.html")
    page.wait_for_selector("#usernameInput", timeout=30000)
    yazi(page, f"{rol} olarak giriş: {kullanici}")
    page.locator("#usernameInput").type(kullanici, delay=60)
    page.locator("#passwordInput").type(SIFRE, delay=25)
    tikla(page, page.locator("#loginButton"), 400)
    page.wait_for_selector(".mx-page", timeout=30000)
    page.wait_for_load_state("networkidle")


def cikis(page):
    page.evaluate("() => window.mx && mx.logout ? mx.logout() : null")
    page.wait_for_timeout(2000)


def mesaj(page, ms=2200):
    ok = page.get_by_role("button", name=re.compile("^(OK|Tamam)$", re.I)).last
    ok.wait_for(timeout=15000)
    page.wait_for_timeout(ms)
    ok.click()
    page.wait_for_load_state("networkidle")


def tarih(page, widget, deger):
    inp = page.locator(f".mx-name-{widget} input").first
    inp.click()
    inp.fill(deger)
    inp.press("Tab")


rapor = os.path.join(OUT, "saglik_raporu.pdf")
with open(rapor, "wb") as f:
    f.write(b"%PDF-1.4 1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj "
            b"trailer<</Root 1 0 R>> %%EOF")

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    ctx = browser.new_context(viewport={"width": W, "height": H}, record_video_dir=GECICI,
                              record_video_size={"width": W, "height": H})
    page = ctx.new_page()

    kart(page, "İK Portalı", ["Mendix 11 ile çalışan self servis ve İK yönetimi",
                              "Senaryo: raporlu izin — talepten onaya, üç rol"], 4000)

    # ---------- Calisan ----------
    giris(page, "calisan1", "Çalışan")
    yazi(page, "Çalışan kendi portalında: izin bakiyesi, duyurular, belgeler", 3000)
    git(page, "izinlerim")
    yazi(page, "İzinlerim: bakiye ve geçmiş talepler", 2500)
    tikla(page, page.locator(".mx-name-btnYeni"))
    page.wait_for_selector(".mx-name-cbTur", timeout=15000)
    yazi(page, "Yeni talep: Raporlu İzin")
    page.locator(".mx-name-cbTur").click()
    page.wait_for_timeout(700)
    page.get_by_role("option", name="Raporlu İzin").click()
    tarih(page, "dpBaslangic", fmt(BAS))
    tarih(page, "dpBitis", fmt(BIT))
    page.locator(".mx-name-taAciklama textarea").type("Grip, doktor raporu", delay=40)
    page.locator(".mx-name-taAciklama textarea").press("Tab")
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(800)
    tikla(page, page.locator(".mx-name-btnGonder"))
    page.locator(".mx-name-cbTur .alert, .mx-name-cbTur .mx-validation-message").first.wait_for(timeout=10000)
    yazi(page, "Belge zorunlu: rapor eklenmeden talep gönderilemez", 3200)
    tikla(page, page.locator(".mx-name-btnTalepBelgeEkle"))
    page.wait_for_selector(".mx-name-fmIzinBelge", timeout=15000)
    yazi(page, "Raporu ekle (PDF / JPG / PNG, en fazla 10 MB)")
    page.locator(".mx-name-fmIzinBelge input[type=file]").set_input_files(rapor)
    page.wait_for_timeout(1500)
    page.wait_for_load_state("networkidle")
    tikla(page, page.locator(".mx-name-btnIzinBelgeKaydet"))
    page.wait_for_selector(".mx-name-txtTalepBelgeAd", timeout=15000)
    vurgula(page, page.locator(".mx-name-lvTalepBelgeler"), 1500)
    yazi(page, "Rapor eklendi, şimdi gönderilebilir")
    tikla(page, page.locator(".mx-name-btnGonder"))
    yazi(page, "Raporlu izin yasal hak: talep yöneticiyi atlayıp doğrudan İK onayına gider", 3500)
    mesaj(page)
    cikis(page)

    # ---------- Yonetici ----------
    giris(page, "yonetici1", "Yönetici")
    git(page, "izin-onay")
    yazi(page, "Yönetici: raporlu izin onayına gelmez, bilgi olarak İK'daki talepler listesinde görünür", 4000)
    tikla(page, page.locator(".mx-name-lvEkipIK .mx-name-ctnEkipIKKart").filter(has_text="Raporlu").filter(has_text="Kemal").first)
    page.wait_for_selector(".mx-name-txtDetayBelgeYonetici", timeout=15000)
    page.wait_for_timeout(800)
    vurgula(page, page.locator(".mx-name-ctnDetayBelgeler"), 300)
    yazi(page, "Yönetici raporu göremez, yalnızca eklendiğini görür (KVKK: özel nitelikli veri)", 4500)
    yazi(page, "Onayla / Reddet yok: rapor yöneticinin takdirine bağlı değil", 3500)
    cikis(page)

    # ---------- IK ----------
    giris(page, "ik1", "İK uzmanı")
    git(page, "izin-onay")
    yazi(page, "İK: onayını bekleyen talepler", 2500)
    tikla(page, page.locator(".mx-name-dgIK [role=row]").filter(has_text="Raporlu").filter(has_text="Kemal").first.locator(".mx-name-lbIKDetay"))
    page.wait_for_selector(".mx-name-btnIKOnayla", timeout=15000)
    page.wait_for_timeout(800)
    vurgula(page, page.locator(".mx-name-lvDetayBelgeler"), 300)
    yazi(page, "İK raporu görür; her indirme denetim kaydına yazılır", 3800)
    tikla(page, page.locator(".mx-name-btnIKOnayla"))
    yazi(page, "İK onayı: izin kesinleşti (raporlu izin yıllık izin bakiyesinden düşmez)", 3500)
    mesaj(page)
    git(page, "izin-takvimi")
    yazi(page, "Ekip izin takvimi: birim seçilir")
    tikla(page, page.locator(".mx-name-cbTakvimBirim"), 500)
    page.wait_for_timeout(500)
    page.get_by_role("option", name="Üretim", exact=True).first.click()
    page.wait_for_timeout(2000)
    yazi(page, "Kemal'in raporlu izni takvimde; onaylı, bekleyen ve tatil ayrı renkte", 4500)
    git(page, "rapor-birim-izin")
    yazi(page, "Raporlar: veritabanında toplanır, Excel'e aktarılır", 3500)
    cikis(page)

    kart(page, "İK Portalı", KAPANIS, 4500)

    video_yolu = page.video.path()
    ctx.close()
    browser.close()

webm = os.path.join(VIDEO, "hikaye.webm")
shutil.move(video_yolu, webm)
shutil.rmtree(GECICI, ignore_errors=True)
mp4 = os.path.join(VIDEO, "hikaye.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", webm, "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-r", "30", mp4], check=True)
print("OK  ", mp4, round(os.path.getsize(mp4) / 1024), "KB")
