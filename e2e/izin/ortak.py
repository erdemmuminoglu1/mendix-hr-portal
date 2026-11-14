"""Shared helpers for the IKPortal izin E2E scripts (Playwright + installed Edge)."""
import os
from playwright.sync_api import sync_playwright, expect

BASE = "http://127.0.0.1:8080"
SIFRE = "Karacam-Test-2026"
OUT = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(OUT, exist_ok=True)


def tarayici(p, mobil=False):
    browser = p.chromium.launch(channel="msedge", headless=True)
    if mobil:
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
    else:
        ctx = browser.new_context(viewport={"width": 1366, "height": 900})
    return browser, ctx


def giris(ctx, kullanici):
    page = ctx.new_page()
    page.on("console", lambda m: m.type == "error" and print(f"  [console:{kullanici}] {m.text}"))
    page.goto(BASE + "/login.html")
    page.fill("#usernameInput", kullanici)
    page.fill("#passwordInput", SIFRE)
    page.click("#loginButton")
    page.wait_for_selector(".mx-page", timeout=30000)
    page.wait_for_load_state("networkidle")
    return page


def git(page, url):
    page.goto(BASE + "/p/" + url)
    page.wait_for_selector(".mx-page", timeout=30000)
    page.wait_for_load_state("networkidle")


def ekran(page, ad):
    path = os.path.join(OUT, ad + ".png")
    page.screenshot(path=path, full_page=True)
    return path


def menu_metni(page):
    return page.locator(".mx-navigationtree, .navbar, .region-sidebar").first.inner_text()


def cikis(page):
    """Oturumu kapat (deneme lisansi eszamanli oturum sayisini sinirlar)."""
    try:
        page.evaluate("() => window.mx && mx.logout ? mx.logout() : null")
        page.wait_for_timeout(1500)
    except Exception as e:
        print("  cikis hatasi:", e)
