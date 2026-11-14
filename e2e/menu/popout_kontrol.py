import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "izin"))
from ortak import giris, git, cikis
from playwright.sync_api import sync_playwright
OUT = os.path.join(os.path.dirname(__file__), "out")
with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    ctx = b.new_context(viewport={"width": 1366, "height": 900}, color_scheme="dark")
    ik = giris(ctx, "ik1"); git(ik, "bordrolar")
    nav = ik.locator(".region-sidebar").first
    w = nav.bounding_box()["width"]; print("kenar cubugu genisligi:", w)
    for oge, bekle in [("Bordro yükle", ".mx-name-fmZip")]:
        nav.locator("li.mx-navigationtree-has-items").filter(has_text="Bordro yükle").locator("a").first.click(); ik.wait_for_timeout(600)
        nav.get_by_text(oge, exact=True).click(); ik.wait_for_selector(bekle, timeout=20000)
        ik.mouse.move(900, 600); ik.wait_for_timeout(1000)
        print(oge, "-> alt menu acik kaldi mi:", nav.get_by_text("Belge talepleri", exact=True).is_visible())
        ik.screenshot(path=os.path.join(OUT, f"popout_{oge.replace(' ', '_')}.png"))
    cikis(ik); b.close()
