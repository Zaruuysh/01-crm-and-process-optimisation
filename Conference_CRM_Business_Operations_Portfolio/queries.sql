-- GIC Conference CRM sample reporting queries. First set :event_id in a SQL client.

-- 1. Company coverage for a conference
SELECT company, priority, segment, connected_people, accounts_covered, coverage
FROM v_event_coverage WHERE event_id = :event_id ORDER BY connected_people DESC,company;

-- 2. Actual connected individuals who work at one of the conference's target companies
SELECT company, first_name, last_name, job_title, linkedin_account, status, linkedin_url
FROM v_matching_connections WHERE event_id = :event_id ORDER BY company,last_name;

-- 3. Target companies with no current LinkedIn connection on a tracked account
SELECT company, priority, segment FROM v_uncovered_companies
WHERE event_id = :event_id ORDER BY priority, company;

-- 4. Dedupe review — do not delete automatically
SELECT p.first_name,p.last_name,c.name AS company,d.records,d.contact_ids
FROM v_duplicate_contacts d JOIN contacts p ON p.id=CAST(SUBSTR(d.contact_ids,1,INSTR(d.contact_ids||',',',')-1) AS INTEGER)
JOIN companies c ON c.id=d.company_id;

-- 5. LinkedIn account coverage by target companies
SELECT a.label, COUNT(DISTINCT p.id) AS distinct_connected_people,
       COUNT(DISTINCT c.id) AS target_companies_reached
FROM connections x
JOIN linkedin_accounts a ON a.id=x.account_id
JOIN contacts p ON p.id=x.contact_id
JOIN companies c ON c.id=p.company_id
JOIN target_companies t ON t.company_id=c.id
WHERE x.status='Connected' AND t.event_id=:event_id
GROUP BY a.id ORDER BY distinct_connected_people DESC;

-- 6. Campaign outreach funnel by event
SELECT COALESCE(c.name,'Unassigned') AS campaign,
 COUNT(*) AS activities,
 SUM(CASE WHEN o.status='Sent' THEN 1 ELSE 0 END) AS sent,
 SUM(CASE WHEN o.status='Replied' THEN 1 ELSE 0 END) AS replied,
 SUM(CASE WHEN o.next_followup<=DATE('now') AND o.status NOT IN ('Closed') THEN 1 ELSE 0 END) AS due_followups
FROM outreach o LEFT JOIN campaigns c ON c.id=o.campaign_id
WHERE o.event_id=:event_id GROUP BY o.campaign_id ORDER BY activities DESC;

-- 7. Sponsorship pipeline by stage (GBP illustrative; currency stored by event)
SELECT stage,COUNT(*) AS opportunities, SUM(value) AS unweighted_value,
 SUM(CASE WHEN stage IN ('Won','Lost') THEN 0 ELSE value*probability/100.0 END) AS weighted_open_value
FROM sponsor_opportunities WHERE event_id=:event_id GROUP BY stage;

-- 8. Suppressed contacts or Do Not Contact; exclude in outbound workflow
SELECT p.id,p.first_name,p.last_name,c.name AS company,p.do_not_contact,
 COALESCE(GROUP_CONCAT(s.channel||': '||s.reason),'') AS suppressions
FROM contacts p JOIN companies c ON c.id=p.company_id
LEFT JOIN suppressions s ON s.contact_id=p.id
WHERE p.do_not_contact=1 OR s.id IS NOT NULL GROUP BY p.id;

-- GIC-SPECIFIC RESEARCH AND PROGRAMME REPORTS
SELECT e.code,e.name,r.research_topic,r.challenge,r.desired_takeaway,r.status
FROM research_interviews r JOIN events e ON e.id=r.event_id
ORDER BY e.event_date,r.priority;

-- Practitioner faculty readiness, event by event
SELECT e.code, c.first_name||' '||c.last_name AS speaker, b.case_study_focus,
 b.prep_status,b.briefing_date,b.slides_due,b.slides_received
FROM speaker_briefings b JOIN events e ON e.id=b.event_id
JOIN contacts c ON c.id=b.contact_id ORDER BY e.code,b.prep_status;

-- Event-partner benefits against targets
SELECT * FROM v_partner_value ORDER BY event_id,company;

-- Documented PUBLIC event editions only; not internal registrations
SELECT * FROM v_gic_history ORDER BY year DESC,series;
