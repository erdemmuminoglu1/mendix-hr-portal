# Case study: HR Portal (Mendix 11)

🇹🇷 Türkçesi: [VAKA-CALISMASI.md](VAKA-CALISMASI.md)

## The problem

A mid-sized manufacturer (180 employees, two sites, blue- and white-collar staff) runs leave, payslips, documents
and announcements over e-mail, paper and Excel. The results are familiar: lost requests, no clear record of who
approved what, phone calls just to find out who is on leave when, and policy announcements nobody can prove were
read.

## The solution

A single web portal serving four roles:

- **Employees** open their own requests, follow their status, and download their payslips and documents.
- **Managers** approve or reject (with a reason) their team's requests on one screen and see the team calendar.
- **HR specialists** give the second approval, upload payslips, prepare documents, publish announcements and run
  reports.
- **System admins** manage users and settings.

![Team leave calendar](ekran/11_ik_takvim.png)

## Design decisions and why

| Decision | Why |
|---|---|
| **Authorisation on the server, with XPath entity access rules** | In the Mendix 11 client, when a page's data request is replayed with an unauthorised session, the server can still answer 200. What protects the data is entity access, not page access — verified by replaying requests in the browser. Hiding things in the UI is not enough. |
| **Managers cannot see their team's payslips** | A business rule. With `revoke read (...)` those attributes are never sent in the runtime response at all (checked by inspecting the response). |
| **Leave documents: a separate entity, invisible to managers** | A medical report is special-category personal data under KVKK (Turkey's data-protection law). The document is its own `FileDocument` entity, so it gets its own access rule: the owner and HR only, nothing for the manager role; the manager only sees how many documents are attached. Submission is blocked without a document for leave types that require one, and every download is written to the audit log. Verified in the browser: the manager's server responses do not contain the file. |
| **Statutory leave skips the manager** | Sick, bereavement, marriage, birth and paternity leave are rights under Turkish labour law, not the manager's call: a manager who could reject a doctor's report would leave a record that does not match reality. A flag on the leave type (`YoneticiOnayiGerekmez`) sends these requests straight to HR, which checks the document; the manager sees them in a separate list but has no approve / reject buttons. Found while testing the sick-leave flow: the manager could reject a request whose document they were not allowed to see. |
| **Targeted announcements: audience computed on save** | XPath cannot compare two attributes, and there is no path from an announcement to the employee in the session, so a location / collar-type condition can't be written as an access rule. Instead the audience is written to the `Duyuru_Hedef` list when the announcement is saved, and the rule checks that list. |
| **Reports as view entities** | Aggregation happens in the database; no fetching a list in a microflow and counting it. Because OQL can't filter child rows in a left join and can't aggregate a grouped expression in the same query, a two-layer view is used (row-level view → aggregate). |
| **Calendar from non-persistent objects** | Without touching entity access rules, the server decides that an employee only sees "on leave" while managers and HR see type and status. Role and scope are re-evaluated on the server on every call; nothing coming from the client is trusted. |
| **Apache PDFBox for PDFs** | Licence (Apache 2.0): AGPL alternatives are a risk for an in-house product. Embedded font for Turkish characters. |
| **Model as scripts (MDL)** | Every change is reviewable, repeatable and version-controlled. Scripts are idempotent: a second run writes nothing. |

## Quality

- **89 automated microflow tests** (day count, statutory entitlement, balance, overlap, approval flow, payslip
  distribution, announcement versioning, reports), all passing.
- **Browser end-to-end scenarios** (Playwright): flows for every role, 403 on unauthorised access, Excel export,
  mobile layout.
- **Gates:** syntax → mxbuild (0 errors) → lint (0 errors, 0 warnings) → tests.

## In numbers

| | |
|---|---|
| Custom modules | 6 |
| Entities | 38 |
| Microflows | 208 |
| Pages | 52 |
| Automated tests | 89 |
| Roles | 4 |

## Limitations

No payroll engine, social security (SGK) or e-signature integration; notifications are in-app (e-mail is left out
on purpose); cloud deployment is not configured yet. These are the scope of a next phase (see the
[README](../README.md)).
