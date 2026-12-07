# Conference CRM & Business Operations Improvement

**Business operations analysis portfolio | Sarah Farooq | Version 0.1**

## Project overview

I started this project after gaining experience in data administration and delegate outreach within the B2B conferences industry. Working with contact lists, company data and outreach records made me interested in how a more centralised system could improve the way different teams manage information and monitor performance.

My aim was to explore what a conference-focused CRM could look like if it were designed around the actual operational needs of a conference business, rather than treating it as a general sales database. I used Global Insight Conferences (GIC) as the inspiration for this independent prototype.

This is a portfolio demonstration, not an official GIC system or a live implementation. All operational data is fictional. Public conference references are stored separately from the sample CRM records.

## The business problem

When information is spread across separate spreadsheets and outreach accounts, it can become difficult to establish which companies have already been contacted, which audiences still need attention and how an individual conference is progressing. Repeated manual checks also take time away from more valuable work.

I wanted to address four areas in particular:

- Reducing repetitive data checks and identifying potential duplicate records.
- Improving visibility of contact history across outreach accounts.
- Making conference performance easier to monitor at both event and portfolio level.
- Bringing delegate acquisition, production and sponsorship into a more consistent operational structure.

## My approach

I began by considering the information each department would need and how that information relates to an individual conference. I separated shared company and contact records from event-specific activities, so that the same contact can be relevant to several conferences without requiring a separate master record for each event.

The resulting prototype uses a relational SQLite database, a browser-based interface and a separate Excel workbook. I included SQL reports to demonstrate how the data could support day-to-day operational decisions. This project was developed with AI-assisted coding and documentation; my focus is on understanding the business requirements, structuring the workflow and evaluating how the proposed solution could be used.

## What the prototype does

| Area | Functionality | Intended business benefit |
| --- | --- | --- |
| Conference management | Portfolio overview and individual conference dashboards | Visibility of progress across events |
| Delegate acquisition | Event-specific target lists, company coverage and registrations | Identify gaps in audience development |
| Data management | Shared contact and company records, CSV import and duplicate review | Improve consistency and reduce repeated checks |
| Outreach | Account-level connection history, follow-up tasks and message templates | Coordinate outreach and reduce repeat contact |
| Production | Audience research, agenda planning, speaker invitations and briefings | Track programme development in one place |
| Sponsorship | Opportunity stages, weighted forecasts and partner objectives | Monitor commercial opportunities and delivery |
| Event operations | Delegate objectives, networking appointments and feedback | Track the attendee experience |

## How the data is structured

Companies and contacts form the shared master data. Each conference has its own target companies, campaigns, registrations, speaker activity and sponsorship opportunities. LinkedIn connections are stored against both the contact and the account, allowing the CRM to distinguish between an individual and their connection history.

```mermaid
flowchart TD
    P[Conference portfolio] --> E[Individual conference]
    M[Shared company and contact records] --> E
    E --> D[Delegate acquisition and outreach]
    E --> S[Speaker recruitment and production]
    E --> C[Sponsorship and partnerships]
    E --> O[Event operations and feedback]
    D --> R[Reporting and operational decisions]
    S --> R
    C --> R
    O --> R
```

The Excel workbook provides an alternative way of exploring the process, including target-company matching and event-level reporting. It is independent of the browser database and does not automatically synchronise with it.

## Demonstration and results

The sample database includes two fictional conferences, 16 fictional company records, 28 fictional contact records and two example outreach accounts. These records are intended to show how the workflow operates, not to represent actual GIC performance.

The demo allows me to compare company coverage, identify uncovered target companies, review account-level connections, track registrations and examine weighted sponsorship opportunities. I also checked that importing a target company for one conference does not change another conference's target list.

I have not measured actual time savings or commercial uplift from this prototype. Those would need to be evaluated through an approved pilot against a documented baseline.

For more detail, see my [business case and process analysis](docs/business-case.md), [KPI definitions](docs/kpi-definitions.md), [demonstration walkthrough](docs/demo-walkthrough.md) and [implementation roadmap](docs/implementation-roadmap.md).

## Tools used

| Tool | Purpose |
| --- | --- |
| Excel | Data organisation, matching, validation and dashboard design |
| SQL and SQLite | Relational data model, reporting and data integrity |
| Python | Local application, sample data generation and CSV handling |
| HTML, CSS and JavaScript | Browser interface |
| GitHub Actions and Python unittest | Repeatable application smoke tests |

## Running the demo locally

Python 3.10 or later is required; no additional Python libraries are needed.

```bash
python3 seed_demo.py
python3 app.py
```

Open [http://127.0.0.1:8765](http://127.0.0.1:8765) in a browser. On Windows, use `py` instead of `python3` if necessary. Stop the application with `Ctrl+C`.

The seed script resets the local demo database. Only run it when setting up the project or intentionally resetting the fictional records. The database is excluded from Git. Run the automated checks using:

```bash
python3 -m unittest discover -s tests -v
```

To explore the spreadsheet version, open `GIC_Conference_CRM.xlsx` in Microsoft 365 Excel and select a conference in the `START HERE` sheet. Some matching reports require modern dynamic-array formulas.

## Repository contents

| File or folder | Description |
| --- | --- |
| `app.py` | Local CRM application |
| `schema.sql` | Database tables, relationships and views |
| `seed_demo.py` | Fictional demonstration records |
| `queries.sql` | SQL reports for operational analysis |
| `GIC_Conference_CRM.xlsx` | Excel-based CRM and reporting prototype |
| `GIC_Public_Conference_Archive_Sample.csv` | Selected public conference references |
| `sample_*.csv` | Fictional import examples |
| `docs/` | Business analysis, metric definitions, research sources and roadmap |
| `tests/` | Automated smoke tests |
| `.github/workflows/` | GitHub Actions test workflow |

## Limitations and next steps

This is an early-stage proof of concept. It does not currently have user authentication, role-based access, a live LinkedIn or email integration, automatic message sending or a production deployment. Matching is based on normalised names and still needs manual review. The public conference archive is a selected research sample, not a comprehensive or independently reverified history.

My next step would be to validate the requirements with stakeholders, agree on data standards, test a small approved pilot and measure the impact on operational efficiency. I would also prioritise access controls, data protection, audit trails and integration requirements before considering any live use.

## About me

I am an Economics graduate with an interest in business operations, data analysis and process improvement. I developed this portfolio project to apply my analytical skills to a practical business problem and explore how better data management can support operational decision-making.

This independent educational project is not affiliated with or endorsed by GIC. No live employer records should be added to this repository. Public release of employer-related material should be reviewed against applicable confidentiality and intellectual property obligations.
