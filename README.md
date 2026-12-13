# HR Portal — Employee Self-Service & HR Management (Mendix 11)

![Mendix](https://img.shields.io/badge/Mendix-11.15-0595DB)
![Microflow tests](https://img.shields.io/badge/microflow%20tests-86-2ea44f)
![E2E](https://img.shields.io/badge/e2e-Playwright-45ba4b)
![License](https://img.shields.io/badge/license-MIT-blue)

A role-based **HR portal** for a fictional Turkish manufacturer, **Karaçam Endüstri A.Ş.** (aluminium profiles,
180 employees, HQ in İzmir + factory in Manisa). Employees manage their own leave, payslips, documents and
personal-data changes; managers approve their team's leave; HR runs the whole process and reports on it.

> 6 custom modules · 38 entities · 209 microflows · 52 pages · 89 automated microflow tests · 4 roles
>
> 📄 **[Case study: problem, design decisions and why](docs/CASE-STUDY.md)** · 🇹🇷 [Türkçe README](README.tr.md)

The user interface and the domain model are in Turkish, matching the scenario (Turkish labour law, SGK, local
holidays). The documentation is in English.

![HR home page](docs/ekran/08_ik_anasayfa.png)

## Features

| Area | What it does |
|---|---|
| **Leave management** | Request → manager approval → HR second approval when needed; **statutory leave (sick, bereavement, marriage, birth, paternity) is not at the manager's discretion and goes straight to HR**; mandatory rejection reason; balance and overlap checks; weekends, public holidays and half days; statutory annual leave by seniority and age; **supporting documents required** for sick, marriage, birth and paternity leave (request cannot be submitted without one) |
| **Team leave calendar** | Monthly heat map (person × day). Approved, half-day, pending, weekend and holiday in distinct colours. Employees only see "on leave"; leave type is visible to managers and HR only |
| **Payslips** | HR uploads one ZIP; files are matched to employees by registry number; unmatched files are reported; employees can download only their own payslips |
| **Document requests** | Employment certificate, salary letter, social-security statement. HR uploads the document **or the employment certificate is generated as a PDF** (Apache PDFBox, embedded font for Turkish characters) |
| **Announcements** | Targeted by unit, location, collar type and position; mandatory reading with deadline; **editing the text creates a new version and requires re-confirmation** |
| **HR reports** | Leave usage by unit, leave-type distribution, announcement read rates, document turnaround — aggregated in the database with **view entities**, **export to Excel** |
| **Security & audit** | 4 roles, XPath entity access rules, attribute-level permissions, audit log |
| **PDF leave form** | Downloadable form for approved leave requests |

**Same sick-leave request, two roles:** sick leave is a statutory right, so the request skips the manager and goes straight
to HR. The manager sees it, but cannot approve or reject it and cannot see the medical report (special-category data
under KVKK), only that one is attached; HR sees and downloads it, and every download is audited.

![Manager cannot see the medical report, HR can](docs/ekran/izin_belge.gif)

## Screenshots

| Employee: home | Team leave calendar (HR) |
|---|---|
| ![](docs/ekran/01_calisan_anasayfa.png) | ![](docs/ekran/11_ik_takvim.png) |

| Manager: pending approvals | HR report: leave by unit |
|---|---|
| ![](docs/ekran/06_yonetici_onay_bekleyenler.png) | ![](docs/ekran/14_rapor_birim_izin.png) |

| Employee: my leave | HR: announcement management |
|---|---|
| ![](docs/ekran/02_calisan_izinlerim.png) | ![](docs/ekran/12_ik_duyuru_yonetimi.png) |

Responsive down to 390 px: [home](docs/ekran/m1_mobil_anasayfa.png) · [my leave](docs/ekran/m2_mobil_izinlerim.png) · [approval](docs/ekran/m3_mobil_onay.png).
All screens: [`docs/ekran/`](docs/ekran/).

## Roles and access model

| Role | Sees / does |
|---|---|
| **Employee** (`Calisan`) | Only their own record, leave, payslips and documents; reads and confirms announcements |
| **Manager** (`Yonetici`) | Employee rights plus their team's leave requests and history; approves / rejects. **Cannot see the team's payslips, personnel documents or leave documents (e.g. medical reports)** |
| **HR specialist** (`IKUzmani`) | All records, publishing announcements, payslip upload, document preparation, reports |
| **System admin** | Users and settings |

Access is enforced on the **server** with XPath entity rules: "own record" resolves through
`Calisan_Account = [%CurrentUser%]`, "my team" through `Calisan_Yonetici/Calisan_Account = [%CurrentUser%]`.
Hiding things in the UI is only a convenience — a non-HR user who opens a report page directly gets a 403, and
replaying a page's data request with another user's session returns nothing it shouldn't (verified in the browser
tests).

## Architecture

```mermaid
flowchart TB
    subgraph Feature modules
        Izin["Izin<br/>leave, balances, calendar, PDF form"]
        Bordro["Bordro<br/>payslip ZIP upload"]
        Belge["Belge<br/>document & data-change requests"]
        Icerik["Icerik<br/>announcements, home pages"]
    end
    IK["IK_Temel<br/>employee, unit, position, job description"]
    Ortak["Ortak<br/>audit log, demo data, startup"]
    Izin --> IK
    Bordro --> IK
    Belge --> IK
    Icerik --> IK
    Izin & Bordro & Belge --> Ortak
```

Leave request life cycle (HR approval is required for some leave types, or annual leave longer than 10 days; statutory
leave types skip the manager):

```mermaid
stateDiagram-v2
    [*] --> Taslak
    Taslak --> Bekliyor: submit
    Taslak --> YoneticiOnayladi: submit (statutory leave, or employee has no manager)
    Bekliyor --> YoneticiOnayladi: manager approves, HR approval needed
    Bekliyor --> Onaylandi: manager approves
    YoneticiOnayladi --> Onaylandi: HR approves
    Bekliyor --> Reddedildi: manager rejects (reason)
    YoneticiOnayladi --> Reddedildi: HR rejects (reason)
    Taslak --> IptalEdildi: owner cancels
    Bekliyor --> IptalEdildi: owner cancels
    YoneticiOnayladi --> IptalEdildi: owner cancels
    Onaylandi --> [*]
```

Key decisions (details and reasoning in the [case study](docs/CASE-STUDY.md)):

- **Business rules live in small sub-microflows** — day count, statutory entitlement, balance, overlap, whether
  HR approval is needed (`SUB_Izin_GunHesapla`, `SUB_Izin_HakEdilen`, …) — each covered by unit tests.
- **Reports are view entities (OQL)**: aggregation happens in the database, not by looping over lists in a
  microflow. Two-layer views work around OQL limits (row-level view → aggregate view).
- **Calendar built from non-persistent objects**, so privacy rules (employees don't see leave types) are applied
  on the server without loosening entity access.
- **Targeted announcements**: XPath can't compare two attributes, so the audience is computed when the
  announcement is saved and stored as a reference set that the access rule checks.
- **PDF with Apache PDFBox (Apache 2.0)**; AGPL libraries deliberately avoided.
- **Audit trail**: payslip, leave and document operations are written to `DenetimKaydi`, including every download of a leave document.

## Quality gates

Every change goes through the same gates, in this order:

| Gate | Result |
|---|---|
| Syntax and reference check | clean |
| `mxbuild` (docker check) | **0 errors** |
| Microflow tests (`mxcli test`) | **89 / 89** passing |
| Browser end-to-end scenarios ([`e2e/`](e2e/README.md), Playwright) | all roles: leave, payslips, documents, announcements, calendar, PDF, reports |
| Lint (`mxcli lint`) | 0 errors, 0 warnings (27 info notes: intended row-level access) |
| Idempotency | running a script a second time writes nothing |

## Running locally

Requirements: Windows or Linux, [mxcli](https://github.com/mendixlabs/mxcli/releases) (download into the project
root as `mxcli` / `mxcli.exe`), the Mendix runtime (installed automatically), Python 3 for the browser tests only.
You can also open `IKPortal.mpr` in **Mendix Studio Pro 11.15** and run it from there.

```bash
# Start with the built-in HSQLDB (no separate database needed)
./mxcli run --local --db-type hsqldb --detach -p IKPortal.mpr
./mxcli run wait -p IKPortal.mpr            # http://localhost:8080

# Or with realistic activity data for a demo (leave requests, announcements, document requests)
./mxcli run --local --db-type hsqldb --constant Ortak.VitrinVeriYukle=true --detach -p IKPortal.mpr
```

Demo accounts (password for all: `Karacam-Test-2026`):

| User | Role | Try |
|---|---|---|
| `calisan1` | Employee | Request leave, check the calendar and announcements |
| `yonetici1` | Manager | Approve / reject the team's pending leave |
| `ik1` | HR specialist | Upload payslips, prepare documents, reports, Excel export |

Tests: `./mxcli test tests/ -p IKPortal.mpr --local` · Browser scenarios: see [`e2e/README.md`](e2e/README.md).

## How it was built

I built the app with an AI-assisted workflow, using **Claude Code** as my AI tool. I defined the requirements, the
scope, who may see which data under KVKK (Turkey's data protection law) and the acceptance criteria
([`docs/GEREKSINIMLER.md`](docs/GEREKSINIMLER.md)). Most of the code was generated under that direction; I reviewed
each step and verified it with automated tests and browser scenarios. I built the leave-document entity, its
association and its access rules (no access for managers) myself in Studio Pro.

The model is kept under version control as scripts in **MDL (Mendix Definition Language)** with
[mxcli](https://github.com/mendixlabs/mxcli) (`mdlsource/00..25_*.mdl`). Every script can be re-run safely
(idempotent), so each change is reviewable as text; the project still opens and can be edited in Studio Pro as usual.

## Repository map

| Path | Contents |
|---|---|
| `mdlsource/` | Model scripts: data model, security, microflows, pages, reports; `migrasyon/` holds one-off migrations |
| `tests/` | Microflow unit tests (89) |
| `e2e/` | Playwright browser scenarios |
| `docs/` | Case study, requirements, screenshots |
| `IKPortal.mpr`, `mprcontents/` | The Mendix project itself |

## Known limitations

- No integration with a real payroll engine, social security (SGK) or e-signature; HR uploads payslip files.
- No e-mail / SMS notifications by design; notifications are in-app.
- The read-rate column of the announcement report is not included in the Excel export.
- No cloud deployment is configured in this repository; the trial licence limits local use (e.g. concurrent sessions).

### Before production use

This is a portfolio project. Before a real company could use it, it would need:

| Area | What is needed |
|---|---|
| KVKK and labour law | Privacy notice, explicit consent where required, retention and deletion periods; leave calculations checked by legal / HR |
| Authentication | Single sign-on with company accounts (Entra ID / SAML / OIDC); users provisioned from the HR system |
| Notifications | E-mail or Teams notifications for pending approvals, approval / rejection and mandatory announcements |
| Scheduled jobs | Year-end leave carry-over, balance renewal, read-deadline reminders |
| Integrations | Payroll system, SGK, e-signature; kiosk or mobile access for blue-collar staff |
| Operations | Separate test / acceptance / production environments, backups, monitoring, penetration testing |
| Demo data | Turn off the demo data and the demo accounts whose password is in this README (`ASU_DemoVeri`, `Ortak.VitrinVeriYukle`) |
| Cost | Mendix licence per user and hosting |

## License

[MIT](LICENSE). Third-party components keep their own licences.
