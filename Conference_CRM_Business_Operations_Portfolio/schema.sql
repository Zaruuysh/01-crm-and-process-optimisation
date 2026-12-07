PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS companies (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL, norm_name TEXT NOT NULL UNIQUE,
 website TEXT, industry TEXT, country TEXT DEFAULT 'UK', tier TEXT DEFAULT 'B', owner TEXT,
 source TEXT DEFAULT 'Manual', notes TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS contacts (
 id INTEGER PRIMARY KEY, first_name TEXT NOT NULL, last_name TEXT NOT NULL,
 company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
 job_title TEXT, seniority TEXT, department TEXT, email TEXT, phone TEXT, linkedin_url TEXT UNIQUE,
 contact_source TEXT DEFAULT 'Manual', verified_at TEXT,
 data_basis TEXT DEFAULT 'Review needed', privacy_notice_date TEXT,
 do_not_contact INTEGER NOT NULL DEFAULT 0 CHECK(do_not_contact IN (0,1)),
 notes TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_contacts_company ON contacts(company_id);
CREATE INDEX IF NOT EXISTS ix_contacts_names ON contacts(last_name, first_name, company_id);
CREATE TABLE IF NOT EXISTS events (
 id INTEGER PRIMARY KEY, code TEXT NOT NULL UNIQUE, name TEXT NOT NULL, series_id INTEGER REFERENCES event_series(id) ON DELETE SET NULL, theme TEXT,
 event_date TEXT, city TEXT, status TEXT DEFAULT 'Planning', delegate_goal INTEGER DEFAULT 0,
 sponsor_goal REAL DEFAULT 0, currency TEXT DEFAULT 'GBP', notes TEXT
);
CREATE TABLE IF NOT EXISTS linkedin_accounts (
 id INTEGER PRIMARY KEY, label TEXT NOT NULL UNIQUE, owner TEXT,
 channel TEXT DEFAULT 'LinkedIn', is_active INTEGER DEFAULT 1, notes TEXT
);
CREATE TABLE IF NOT EXISTS connections (
 id INTEGER PRIMARY KEY, contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
 account_id INTEGER NOT NULL REFERENCES linkedin_accounts(id) ON DELETE CASCADE,
 status TEXT NOT NULL DEFAULT 'Connected' CHECK(status IN ('Connected','Pending','Not connected','Removed')),
 connected_on TEXT, last_checked TEXT, source TEXT DEFAULT 'LinkedIn export',
 UNIQUE(contact_id, account_id)
);
CREATE INDEX IF NOT EXISTS ix_connections_status ON connections(status, account_id);
CREATE TABLE IF NOT EXISTS target_companies (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
 priority TEXT DEFAULT 'Medium', segment TEXT, owner TEXT, notes TEXT,
 UNIQUE(event_id, company_id)
);
CREATE INDEX IF NOT EXISTS ix_targets_event ON target_companies(event_id, company_id);
CREATE TABLE IF NOT EXISTS event_contacts (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
 track TEXT NOT NULL DEFAULT 'Delegate' CHECK(track IN ('Delegate','Sponsor','Speaker','Exhibitor','Partner')),
 stage TEXT DEFAULT 'New', score INTEGER DEFAULT 0 CHECK(score BETWEEN 0 AND 100),
 owner TEXT, UNIQUE(event_id, contact_id, track)
);
CREATE TABLE IF NOT EXISTS campaigns (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 name TEXT NOT NULL, channel TEXT DEFAULT 'LinkedIn', audience TEXT,
 status TEXT DEFAULT 'Draft', owner TEXT, start_date TEXT, end_date TEXT
);
CREATE TABLE IF NOT EXISTS outreach (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
 account_id INTEGER REFERENCES linkedin_accounts(id) ON DELETE SET NULL,
 campaign_id INTEGER REFERENCES campaigns(id) ON DELETE SET NULL,
 channel TEXT NOT NULL DEFAULT 'LinkedIn', action TEXT DEFAULT 'Message',
 status TEXT DEFAULT 'Draft', activity_date TEXT, next_followup TEXT,
 owner TEXT, notes TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_outreach_event_contact ON outreach(event_id, contact_id);
CREATE INDEX IF NOT EXISTS ix_outreach_followup ON outreach(next_followup, status);
CREATE TABLE IF NOT EXISTS tasks (
 id INTEGER PRIMARY KEY, event_id INTEGER REFERENCES events(id) ON DELETE SET NULL,
 contact_id INTEGER REFERENCES contacts(id) ON DELETE SET NULL,
 company_id INTEGER REFERENCES companies(id) ON DELETE SET NULL,
 title TEXT NOT NULL, owner TEXT, priority TEXT DEFAULT 'Medium', due_date TEXT,
 status TEXT DEFAULT 'Open', notes TEXT
);
CREATE TABLE IF NOT EXISTS delegates (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
 ticket_type TEXT, registration_status TEXT DEFAULT 'Interested', registered_on TEXT,
 ticket_value REAL DEFAULT 0, attended INTEGER DEFAULT 0 CHECK(attended IN (0,1)),
 UNIQUE(event_id, contact_id)
);
CREATE TABLE IF NOT EXISTS speaker_invitations (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
 topic TEXT, status TEXT DEFAULT 'Prospect', invited_on TEXT, confirmed_on TEXT,
 owner TEXT, UNIQUE(event_id, contact_id)
);
CREATE TABLE IF NOT EXISTS sponsor_opportunities (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE RESTRICT,
 contact_id INTEGER REFERENCES contacts(id) ON DELETE SET NULL,
 package TEXT, stage TEXT DEFAULT 'Prospecting', value REAL DEFAULT 0,
 probability INTEGER DEFAULT 10 CHECK(probability BETWEEN 0 AND 100),
 target_close TEXT, owner TEXT, notes TEXT
);
CREATE TABLE IF NOT EXISTS suppressions (
 id INTEGER PRIMARY KEY, contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
 channel TEXT NOT NULL DEFAULT 'All', reason TEXT NOT NULL, suppressed_on TEXT DEFAULT CURRENT_DATE,
 UNIQUE(contact_id, channel)
);
CREATE TABLE IF NOT EXISTS import_log (
 id INTEGER PRIMARY KEY, imported_at TEXT DEFAULT CURRENT_TIMESTAMP,
 source TEXT, entity TEXT, inserted INTEGER DEFAULT 0, updated INTEGER DEFAULT 0,
 rejected INTEGER DEFAULT 0, notes TEXT
);
CREATE TABLE IF NOT EXISTS templates (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, channel TEXT DEFAULT 'LinkedIn',
 category TEXT, body TEXT NOT NULL, active INTEGER DEFAULT 1
);

-- GIC-first modules: edition history, research, agenda, faculty preparation and partner ROI.
CREATE TABLE IF NOT EXISTS event_series (
 id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, division TEXT, audience TEXT,
 first_documented_year INTEGER, website TEXT, description TEXT, owner TEXT
);
CREATE TABLE IF NOT EXISTS historical_editions (
 id INTEGER PRIMARY KEY, series TEXT NOT NULL, title TEXT NOT NULL, year INTEGER NOT NULL,
 event_date TEXT, city TEXT, sector TEXT, format TEXT,
 evidence_status TEXT NOT NULL DEFAULT 'Public source — review',
 source_url TEXT NOT NULL, source_notes TEXT,
 CHECK (year BETWEEN 2010 AND 2100)
);
CREATE INDEX IF NOT EXISTS ix_historical_year ON historical_editions(year,series);
CREATE TABLE IF NOT EXISTS research_interviews (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 organisation TEXT, interviewee_contact_id INTEGER REFERENCES contacts(id) ON DELETE SET NULL,
 research_topic TEXT NOT NULL, challenge TEXT, desired_takeaway TEXT,
 priority TEXT DEFAULT 'Medium', programme_decision TEXT,
 status TEXT DEFAULT 'Researching', interview_date TEXT, owner TEXT, notes TEXT
);
CREATE TABLE IF NOT EXISTS agenda_sessions (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 session_title TEXT NOT NULL, theme TEXT, session_format TEXT DEFAULT 'Practitioner case study',
 audience_problem TEXT, takeaway TEXT, speaker_contact_id INTEGER REFERENCES contacts(id) ON DELETE SET NULL,
 session_time TEXT, stage TEXT DEFAULT 'Proposed', owner TEXT, notes TEXT
);
CREATE TABLE IF NOT EXISTS speaker_briefings (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
 session_id INTEGER REFERENCES agenda_sessions(id) ON DELETE SET NULL,
 case_study_focus TEXT, prep_status TEXT DEFAULT 'Not started',
 briefing_date TEXT, slides_due TEXT, slides_received TEXT, consent_to_share TEXT,
 owner TEXT, notes TEXT, UNIQUE(event_id,contact_id)
);
CREATE TABLE IF NOT EXISTS partner_objectives (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
 opportunity_id INTEGER REFERENCES sponsor_opportunities(id) ON DELETE SET NULL,
 activation_type TEXT, lead_goal INTEGER DEFAULT 0,
 meetings_goal INTEGER DEFAULT 0, meetings_delivered INTEGER DEFAULT 0,
 leads_reported INTEGER DEFAULT 0, satisfaction_score REAL,
 roi_notes TEXT, owner TEXT
);
CREATE TABLE IF NOT EXISTS delegate_objectives (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 contact_id INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
 goal TEXT NOT NULL, sessions_interest TEXT, peer_matching_interest TEXT,
 achieved TEXT DEFAULT 'Not assessed', action_points TEXT, UNIQUE(event_id,contact_id)
);
CREATE TABLE IF NOT EXISTS networking_appointments (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 attendee_a INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
 attendee_b INTEGER NOT NULL REFERENCES contacts(id) ON DELETE CASCADE,
 purpose TEXT, session_time TEXT, status TEXT DEFAULT 'Requested',
 followup_outcome TEXT, notes TEXT
);
CREATE TABLE IF NOT EXISTS event_feedback (
 id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
 contact_id INTEGER REFERENCES contacts(id) ON DELETE SET NULL,
 respondent_role TEXT DEFAULT 'Delegate',
 satisfaction INTEGER CHECK(satisfaction BETWEEN 1 AND 5),
 useful_sessions TEXT, improvement_area TEXT, return_interest TEXT,
 followup_action TEXT, feedback_date TEXT
);
CREATE VIEW IF NOT EXISTS v_gic_history AS SELECT year,event_date,series,title,sector,city,format,evidence_status,source_url,source_notes FROM historical_editions ORDER BY year DESC,event_date DESC;
CREATE VIEW IF NOT EXISTS v_partner_value AS SELECT p.event_id,c.name AS company,p.activation_type,p.lead_goal,p.leads_reported,p.meetings_goal,p.meetings_delivered,
 CASE WHEN p.lead_goal>0 THEN ROUND(p.leads_reported*100.0/p.lead_goal,1) ELSE NULL END AS lead_goal_pct,
 p.roi_notes FROM partner_objectives p JOIN companies c ON c.id=p.company_id;
CREATE VIEW IF NOT EXISTS v_repeat_delegates AS
 SELECT d.event_id, p.id AS contact_id,p.first_name,p.last_name,c.name AS company,
 COUNT(DISTINCT prior.event_id) AS earlier_registrations
 FROM delegates d JOIN contacts p ON p.id=d.contact_id JOIN companies c ON c.id=p.company_id
 JOIN events current_event ON current_event.id=d.event_id
 JOIN delegates prior ON prior.contact_id=d.contact_id AND prior.event_id<>d.event_id
 JOIN events previous_event ON previous_event.id=prior.event_id AND previous_event.event_date<current_event.event_date
 WHERE d.registration_status='Registered' AND prior.registration_status='Registered'
 GROUP BY d.event_id,p.id;

CREATE VIEW IF NOT EXISTS v_event_coverage AS
 SELECT t.event_id, e.code AS event_code, t.company_id, c.name AS company, t.priority, t.segment,
   COUNT(DISTINCT CASE WHEN cn.status='Connected' THEN cn.contact_id END) AS connected_people,
   COUNT(DISTINCT CASE WHEN cn.status='Connected' THEN cn.account_id END) AS accounts_covered,
   CASE WHEN COUNT(DISTINCT CASE WHEN cn.status='Connected' THEN cn.contact_id END)>0 THEN 'Covered' ELSE 'Uncovered' END AS coverage
 FROM target_companies t
 JOIN events e ON e.id=t.event_id
 JOIN companies c ON c.id=t.company_id
 LEFT JOIN contacts p ON p.company_id=c.id
 LEFT JOIN connections cn ON cn.contact_id=p.id
 GROUP BY t.id;
CREATE VIEW IF NOT EXISTS v_matching_connections AS
 SELECT t.event_id, e.code AS event_code, c.name AS company,
   p.id AS contact_id, p.first_name, p.last_name, p.job_title, p.seniority, p.linkedin_url,
   a.label AS linkedin_account, cn.status, cn.connected_on
 FROM target_companies t
 JOIN events e ON e.id=t.event_id
 JOIN companies c ON c.id=t.company_id
 JOIN contacts p ON p.company_id=c.id
 JOIN connections cn ON cn.contact_id=p.id AND cn.status='Connected'
 JOIN linkedin_accounts a ON a.id=cn.account_id;
CREATE VIEW IF NOT EXISTS v_uncovered_companies AS
 SELECT * FROM v_event_coverage WHERE coverage='Uncovered';
CREATE VIEW IF NOT EXISTS v_duplicate_contacts AS
 SELECT LOWER(TRIM(first_name)) AS first_key, LOWER(TRIM(last_name)) AS last_key,
  company_id, COUNT(*) AS records, GROUP_CONCAT(id) AS contact_ids
 FROM contacts GROUP BY first_key,last_key,company_id HAVING COUNT(*)>1;
CREATE VIEW IF NOT EXISTS v_sponsor_forecast AS
 SELECT event_id, SUM(CASE WHEN stage='Won' THEN value ELSE 0 END) AS closed_value,
 SUM(CASE WHEN stage NOT IN ('Won','Lost') THEN value*probability/100.0 ELSE 0 END) AS weighted_pipeline
 FROM sponsor_opportunities GROUP BY event_id;
CREATE VIEW IF NOT EXISTS v_job_title_queue AS
 SELECT DISTINCT t.event_id, p.id AS contact_id, p.first_name, p.last_name, c.name AS company,
 p.job_title, p.linkedin_url, p.contact_source, p.verified_at
 FROM target_companies t JOIN companies c ON c.id=t.company_id
 JOIN contacts p ON p.company_id=c.id
 WHERE p.job_title IS NULL OR TRIM(p.job_title)='';
CREATE VIEW IF NOT EXISTS v_outreach_ready AS
 SELECT t.event_id, p.id AS contact_id, p.first_name, p.last_name, c.name AS company,
 p.job_title, p.seniority, GROUP_CONCAT(DISTINCT a.label) AS connected_accounts,
 p.linkedin_url, t.priority
 FROM target_companies t JOIN companies c ON c.id=t.company_id
 JOIN contacts p ON p.company_id=c.id
 JOIN connections x ON x.contact_id=p.id AND x.status='Connected'
 JOIN linkedin_accounts a ON a.id=x.account_id
 WHERE p.do_not_contact=0
 AND NOT EXISTS(SELECT 1 FROM suppressions s WHERE s.contact_id=p.id AND s.channel IN ('All','LinkedIn'))
 AND NOT EXISTS(SELECT 1 FROM outreach o WHERE o.event_id=t.event_id AND o.contact_id=p.id AND o.channel='LinkedIn' AND o.status IN ('Sent','Replied','No reply','Closed'))
 GROUP BY t.event_id,p.id;
