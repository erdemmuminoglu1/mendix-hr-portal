"""Kenar cubugu alt menu renkleri: acik/karanlik mod, genis/daraltilmis menu; ekran goruntusu + kontrast."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "izin"))
from ortak import giris, git, cikis
from playwright.sync_api import sync_playwright
OUT = os.path.join(os.path.dirname(__file__), "out"); os.makedirs(OUT, exist_ok=True)
OLC = r"""(lbl) => {
  const a = Array.from(document.querySelectorAll('.region-sidebar li.mx-navigationtree-has-items > ul li a')).find(x => x.innerText.trim() === lbl);
  if (!a) return null;
  const ul = a.closest('ul'), s = getComputedStyle(a);
  const r = a.getBoundingClientRect();
  return {ul: getComputedStyle(ul).backgroundColor, a_bg: s.backgroundColor, renk: s.color, kalin: s.fontWeight, gorunur: r.width > 0 && r.height > 0,
          acik: document.querySelector('.mx-scrollcontainer') ? document.querySelector('.mx-scrollcontainer').className : ''};
}"""
TOGGLE = r"""() => { const b = Array.from(document.querySelectorAll('button, a')).find(e => /toggle|sidebar/i.test(e.className) && e.offsetParent); if (b) { b.click(); return b.className; } return null; }"""
sonuc = []
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    for sema in ["dark", "light"]:
        ctx = b.new_context(viewport={"width": 1366, "height": 900}, color_scheme=sema)
        ik = giris(ctx, "ik1")
        nav = ik.locator(".region-sidebar").first
        for grup in ["İzin yönetimi", "Bordro ve belge yönetimi"]:
            nav.get_by_text(grup, exact=True).click(); ik.wait_for_timeout(500)
        nav.get_by_text("Bordro yükle", exact=True).click(); ik.wait_for_selector(".mx-name-fmZip"); ik.wait_for_timeout(600)
        ik.locator(".region-sidebar").get_by_text("Bordrolar", exact=True).hover(); ik.wait_for_timeout(300)
        for lbl in ["İzin türleri", "Bordro yükle", "Bordrolar"]:
            o = ik.evaluate(OLC, lbl); print(sema, "genis", lbl, o)
        ik.screenshot(path=os.path.join(OUT, f"menu_{sema}_genis.png"))
        t = ik.evaluate(TOGGLE); print("toggle:", t); ik.wait_for_timeout(800)
        ik.mouse.move(900, 500); ik.wait_for_timeout(300)
        ik.screenshot(path=os.path.join(OUT, f"menu_{sema}_daraltilmis_kapali.png"))
        grup = ik.locator(".region-sidebar li.mx-navigationtree-has-items").filter(has_text="Bordro yükle").first
        grup.locator("a").first.click(); ik.wait_for_timeout(700)
        hedef = ik.locator(".region-sidebar").get_by_text("Bordrolar", exact=True)
        if not hedef.is_visible():
            grup.locator("a").first.click(); ik.wait_for_timeout(700)
        if hedef.is_visible():
            hedef.hover(); ik.wait_for_timeout(300)
        else:
            print("  alt menu acilmadi")
        for lbl in ["Bordro yükle", "Bordrolar"]:
            o = ik.evaluate(OLC, lbl); print(sema, "daraltilmis", lbl, o)
        ik.screenshot(path=os.path.join(OUT, f"menu_{sema}_daraltilmis.png"))
        cikis(ik); ctx.close()
    b.close()
