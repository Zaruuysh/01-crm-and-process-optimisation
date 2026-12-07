import sqlite3, re, pathlib, random, csv
ROOT=pathlib.Path(__file__).parent
DB=ROOT/'gic_demo.sqlite'
if DB.exists(): DB.unlink()
con=sqlite3.connect(DB)
con.executescript((ROOT/'schema.sql').read_text())
normalize=lambda s: re.sub(r'\s+',' ',s.strip().lower())
companies=[('Northbridge Analytics','Technology','A'),('Cedarline Capital','Finance','A'),('Marshgate Creative','Marketing','A'),('Brightpath Systems','Technology','B'),('Ashfield Advisory','Consulting','B'),('Bluewater Risk','Finance','A'),('Westhaven Retail','Retail','B'),('Elmstone Research','Research','B'),('Broadview Infrastructure','Infrastructure','B'),('Amberstone Partners','Investment','A'),('Seaward Ventures','Venture Capital','B'),('Clearcrest Insurance','Insurance','B'),('Windermere Data','Data','B'),('Oakridge Pharma','Pharmaceuticals','B'),('Silverlark Consulting','Consulting','B'),('Stratford Digital','Technology','B')]
for name,ind,tier in companies:
 con.execute('INSERT INTO companies(name,norm_name,industry,tier,source) VALUES(?,?,?,?,?)',(name,normalize(name),ind,tier,'DEMO — fictitious'))
con.executemany('INSERT INTO events(code,name,theme,event_date,city,status,delegate_goal,sponsor_goal) VALUES(?,?,?,?,?,?,?,?)',[
 ('FINCX27','Financial Services CX & Loyalty Forum 2027 (DEMO)','Financial services','2027-03-18','London','Planning',250,50000),
 ('COMMS27','Internal Communications & Engagement Forum 2027 (DEMO)','Internal communications','2027-05-12','London','Planning',300,75000)])
con.executemany('INSERT INTO linkedin_accounts(label,owner) VALUES(?,?)',[('Account A','Team A'),('Account B','Team B')])
firsts=['Avery','Jordan','Morgan','Taylor','Rowan','Alex','Cameron','Quinn','Reese','Harper','Frankie','Robin','Sasha','Casey','Blair','Elliot','Devon','Ari','Sam','Jules','Sky','Jamie','Kiran','Charlie','Parker','Rory','Finley','Drew']
lasts=['Example','Demo','Sample','Test','Illustration','Practice','Mock']
titles=['Head of Strategy','Risk Director','Senior Analyst','VP of Operations','Managing Director','Head of Partnerships','Chief Technology Officer','Director of Investment','Data Lead','Conference Partnerships Manager']
random.seed(3)
for i,fn in enumerate(firsts):
 company=(i%16)+1
 ln=f'{lasts[i%len(lasts)]}{i+1}'
 con.execute('INSERT INTO contacts(first_name,last_name,company_id,job_title,seniority,department,contact_source,data_basis,notes) VALUES(?,?,?,?,?,?,?,?,?)',(fn,ln,company,titles[i%len(titles)],'Director' if i%3==0 else 'Manager','Operations','DEMO — fictitious','Review needed','Fictitious test record — not a real person'))
for i in range(1,17):
 con.execute('INSERT INTO target_companies(event_id,company_id,priority,segment) VALUES(?,?,?,?)',(1,i,'High' if i<=6 else 'Medium','Financial services' if i%2==0 else 'Technology'))
for i in range(3,15):
 con.execute('INSERT INTO target_companies(event_id,company_id,priority,segment) VALUES(?,?,?,?)',(2,i,'High' if i%3==0 else 'Medium','Communications & employee engagement'))
for i in range(1,24):
 if i%5==0: continue
 con.execute('INSERT INTO connections(contact_id,account_id,status,connected_on) VALUES(?,?,?,?)',(i,1 if i%2 else 2,'Connected' if i%7!=0 else 'Pending','2026-09-15'))
 if i%6==0:
  con.execute('INSERT INTO connections(contact_id,account_id,status,connected_on) VALUES(?,?,?,?)',(i,2 if i%2 else 1,'Connected','2026-10-03'))
for ev in (1,2):
 con.execute('INSERT INTO campaigns(event_id,name,channel,audience,status,owner) VALUES(?,?,?,?,?,?)',(ev,f'LinkedIn delegate invitations | event {ev}','LinkedIn','Target companies','Active','Outreach'))
for i in range(1,13):
 con.execute('INSERT INTO outreach(event_id,contact_id,account_id,campaign_id,channel,action,status,activity_date,next_followup,owner) VALUES(?,?,?,?,?,?,?,?,?,?)',(1,i,1 if i%2 else 2,1,'LinkedIn','Message',['Sent','Replied','Draft'][i%3],'2026-11-10','2026-11-18' if i%3==0 else None,'Outreach'))
for i in range(1,9):
 con.execute('INSERT INTO tasks(event_id,contact_id,title,owner,priority,due_date,status) VALUES(?,?,?,?,?,?,?)',(1,i,'Review follow-up' if i%2 else 'Verify job title','Outreach','High' if i%3==0 else 'Medium','2026-11-16' if i%2 else '2026-11-20','Open'))
for i in range(1,7):
 con.execute('INSERT INTO delegates(event_id,contact_id,ticket_type,registration_status,registered_on,ticket_value,attended) VALUES(?,?,?,?,?,?,?)',(1,i,'Standard','Registered' if i%2 else 'Interested','2026-11-11',299 if i%2 else 0,0))
for i in range(7,11):
 con.execute('INSERT INTO speaker_invitations(event_id,contact_id,topic,status,invited_on) VALUES(?,?,?,?,?)',(1,i,'Risk and innovation','Invited' if i%2 else 'Confirmed','2026-11-09'))
for i in range(1,6):
 con.execute('INSERT INTO sponsor_opportunities(event_id,company_id,contact_id,package,stage,value,probability,target_close,owner) VALUES(?,?,?,?,?,?,?,?,?)',(1,i,i,'Gold' if i%2 else 'Silver',['Prospecting','Qualified','Proposal','Negotiation','Won'][i-1],[10000,15000,12500,18000,20000][i-1],[10,30,60,80,100][i-1],'2027-01-20','Sponsorship'))
con.execute('INSERT INTO templates(name,channel,category,body) VALUES(?,?,?,?)',('Delegate invite','LinkedIn','Delegate','Hi {first_name}, I am reaching out about {event_name}. Given your work at {company}, I thought this might be relevant. Would you be open to hearing more?'))
con.execute('INSERT INTO templates(name,channel,category,body) VALUES(?,?,?,?)',('Speaker invitation','LinkedIn','Speaker','Hi {first_name}, we are inviting senior industry leaders to contribute to {event_name}. Would you be interested in discussing a possible speaking opportunity?'))
con.execute('INSERT INTO templates(name,channel,category,body) VALUES(?,?,?,?)',('Sponsor introduction','Email','Sponsor','Hello {first_name}, I wanted to introduce {event_name} and explore whether there might be a relevant partnership opportunity for {company}.'))
# Historical source records are public research examples, not company-owned CRM contacts.
with (ROOT/'GIC_Public_Conference_Archive_Sample.csv').open(newline='') as file:
 for row in csv.DictReader(file):
  con.execute('INSERT INTO historical_editions(series,title,year,event_date,city,sector,format,evidence_status,source_url,source_notes) VALUES(?,?,?,?,?,?,?,?,?,?)',
   (row['Series'],row['Title'],int(row['Year']),row['Date'],row['City'],row['Sector'],row['Format'],row['Evidence Status'],row['Source URL'],row['Notes']))
con.executemany('INSERT INTO event_series(name,division,audience,first_documented_year,description) VALUES(?,?,?,?,?)',[
 ('Customer Experience','Customer experience','CX, CRM, loyalty and customer operations leaders',2015,'Recurring conference family; verify complete edition history before migration'),
 ('Digital Pharma Advances','Pharma','Marketing, medical affairs and digital engagement',2019,'Industry-specific practitioner case studies'),
 ('Digital Travel Marketing','Travel','Travel marketing and customer experience leaders',2016,'Recurring marketing-focused series'),
 ('Advanced Email Manchester','Marketing & CRM','Email, automation, CRM and retention professionals',2024,'Manchester editions')])
con.executemany('INSERT INTO research_interviews(event_id,organisation,research_topic,challenge,desired_takeaway,priority,status,owner) VALUES(?,?,?,?,?,?,?,?)',[
 (1,'Fictional client organisation','Financial services customer journeys','Quantifying value from CX initiatives','Practical measurement framework','High','Completed','Production'),
 (2,'Fictional client organisation','Employee engagement','Show impact of internal communications','Actionable case studies','High','Interviewed','Production')])
con.executemany('INSERT INTO agenda_sessions(event_id,session_title,theme,session_format,audience_problem,takeaway,stage) VALUES(?,?,?,?,?,?,?)',[
 (1,'Measuring customer loyalty in financial services (DEMO)','CX measurement','Practitioner case study','Attribution and ROI','Examples of measurable KPIs','In development'),
 (2,'Communication during business change (DEMO)','Employee engagement','Panel','Reaching dispersed teams','Change communications checklist','Proposed')])
con.execute('INSERT INTO speaker_briefings(event_id,contact_id,session_id,case_study_focus,prep_status,briefing_date,owner) VALUES(?,?,?,?,?,?,?)',
 (1,7,1,'Quantified transformation case study','Briefing scheduled','2027-01-15','Production'))
con.execute('INSERT INTO partner_objectives(event_id,company_id,activation_type,lead_goal,meetings_goal,leads_reported,meetings_delivered,roi_notes) VALUES(?,?,?,?,?,?,?,?)',
 (1,1,'Networking host',25,6,18,4,'Illustrative only; confirm lead definitions and explicit sharing permissions'))
con.execute('INSERT INTO delegate_objectives(event_id,contact_id,goal,peer_matching_interest,achieved,action_points) VALUES(?,?,?,?,?,?)',
 (1,1,'Understand practical loyalty ROI methods','Other financial services CX leaders','Not assessed','Follow up after event'))
con.execute('INSERT INTO networking_appointments(event_id,attendee_a,attendee_b,purpose,session_time,status) VALUES(?,?,?,?,?,?)',
 (1,1,2,'Peer discussion on loyalty and measurement','10:45','Requested'))
con.execute('INSERT INTO event_feedback(event_id,contact_id,respondent_role,satisfaction,useful_sessions,return_interest,feedback_date) VALUES(?,?,?,?,?,?,?)',
 (1,3,'Delegate',4,'Practitioner case studies','Maybe','2027-03-18'))
for series in sorted({row['Series'] for row in csv.DictReader((ROOT/'GIC_Public_Conference_Archive_Sample.csv').open(newline=''))}):
 con.execute('INSERT OR IGNORE INTO event_series(name,division,description) VALUES(?,?,?)',(series,'Historical GIC series','Research-based archive example; not a complete edition lineage'))
con.execute('INSERT OR IGNORE INTO event_series(name,division,description) VALUES(?,?,?)',('Financial Services CX & Loyalty','Financial Services','Fictional DEMO conference family'))
con.execute('INSERT OR IGNORE INTO event_series(name,division,description) VALUES(?,?,?)',('Internal Communications & Engagement','Communications','Fictional DEMO conference family'))
con.execute("UPDATE events SET series_id=(SELECT id FROM event_series WHERE name='Financial Services CX & Loyalty') WHERE code='FINCX27'")
con.execute("UPDATE events SET series_id=(SELECT id FROM event_series WHERE name='Internal Communications & Engagement') WHERE code='COMMS27'")
con.commit()
print('Created' ,DB, 'companies',con.execute('select count(*) from companies').fetchone()[0], 'contacts',con.execute('select count(*) from contacts').fetchone()[0])
con.close()
