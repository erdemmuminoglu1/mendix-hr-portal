# End-to-end browser scenarios

Playwright (Python) scripts that drive the real UI as the demo users `calisan1` (employee), `yonetici1` (manager)
and `ik1` (HR specialist), using the Microsoft Edge already installed on Windows. Besides clicking through the UI,
several scenarios replay the page's data requests with another user's session to prove that access rules are
enforced **on the server**, not just hidden in the UI.

## Setup (once)

```bash
python -m venv .venv-e2e
.venv-e2e/Scripts/python -m pip install playwright
.venv-e2e/Scripts/python -m pip install pymupdf      # only for the pdf scenario
```

## Running

Start the app, then run a scenario from the project root:

```bash
./mxcli.exe run --local --db-type hsqldb --detach -p IKPortal.mpr
PYTHONIOENCODING=utf-8 .venv-e2e/Scripts/python e2e/<scenario>/senaryo.py
./mxcli.exe run stop -p IKPortal.mpr      # the app must be stopped before `mxcli test`
```

Scenarios marked **clean DB** expect a fresh database. Between them, stop the app and delete
`deployment/data/database/hsqldb`; demo data and users are reloaded on startup. Screenshots and generated files
go to each scenario's `out/` folder (git-ignored). Scripts log out at the end because the trial licence limits
concurrent sessions.

## Scenarios

| Folder | Covers | DB |
|---|---|---|
| `izin/` | Leave request → manager approval → HR second approval, rejection reason, balance and overlap checks; required leave documents (cannot submit without one, manager cannot see it, HR download is audited) | clean |
| `bordro_belge/` | Bulk payslip ZIP upload and result report, "my payslips" and download, manager cannot see team payslips, document requests, personal-info change requests (IBAN validation), audit log, mobile view | clean |
| `icerik_profil/` | Role-based menus and home pages, targeted and mandatory announcements, "I have read it", my team and employee detail (personal fields not sent to managers), job descriptions and versions, employee movements (promotion, exit) | clean |
| `takvim/` | Team leave calendar: scope per role, privacy (employees see only "on leave"), month navigation, HR unit filter, mobile layout | any |
| `duyuru/` | Announcements targeted by location / collar type, read deadline and overdue warning, new version on edit → re-confirmation, read-status cards | any |
| `pdf/` | PDF leave form for approved requests, auto-generated employment certificate; PDF text is checked with PyMuPDF | any |
| `rapor/` | HR reports and filters; employees and managers get 403 when opening report pages directly | any |
| `menu/` | Sidebar sub-menu colours in light/dark and collapsed/expanded modes; pop-out panel closes after navigation | any |
| `vitrin/` | Not a test: produces the README screenshots (`docs/ekran/`) and walkthrough videos; `hikaye_video.py` records the sick-leave story video (`docs/video/hikaye.mp4`, needs ffmpeg) | clean, with `--constant Ortak.VitrinVeriYukle=true` |

Shared helpers (login, navigation, browser setup) live in `izin/ortak.py`.
