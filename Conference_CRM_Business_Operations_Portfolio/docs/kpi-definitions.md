# KPI definitions

I included the following measures to demonstrate how a CRM could support decisions. These definitions describe the current prototype; the figures are not real business performance.

| KPI | Calculation / definition | Operational use |
| --- | --- | --- |
| Target companies | Count of target-company records linked to the selected conference | Understand the size of an acquisition list |
| Company coverage | Companies with at least one confirmed connection divided by target companies, multiplied by 100 | Prioritise uncovered companies |
| Connected people at targets | Distinct contact IDs with a confirmed connection at companies targeted by the event | Estimate the existing reachable audience |
| Registered delegates | Event delegate records with registration status `Registered` | Track registrations against the event goal |
| Confirmed speakers | Event speaker invitation records with status `Confirmed` | Monitor faculty recruitment |
| Briefed speakers | Briefing records marked `Briefed`, `Slides received` or `Approved` | Monitor preparation progress |
| Due follow-ups | Event outreach records with follow-up date on or before today, excluding `Closed` | Prioritise follow-up review |
| Sponsorship won | Sum of sponsorship values for `Won` opportunities | Monitor closed commercial value |
| Weighted open pipeline | Sum of opportunity value × probability / 100 for opportunities excluding `Won` and `Lost` | Estimate probability-weighted open commercial value |
| Partner lead goal attainment | Leads reported divided by lead goal, multiplied by 100, where the goal is positive | Review delivery against partner objectives |

## Interpretation

- Coverage is based on tracked confirmed connections, not response rate or permission to contact. A company may be covered by several individuals or accounts but should count only once in the numerator.
- Where no target list exists, the prototype shows coverage as 0%; in a production report I would display it as not applicable.
- Outreach activities are not the same as unique people or conversions. A reliable conversion funnel would require consistently defined stage transitions and cohort dates.
- The weighted pipeline is an estimate, not recognised revenue or a calibrated forecast.
- Duplicate candidates based on name and company require review; identical names are not proof of identical identity.
- Some counts depend on the current date. The demo does not use a fixed reporting cut-off for overdue work.
