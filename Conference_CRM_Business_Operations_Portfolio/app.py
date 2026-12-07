#!/usr/bin/env python3
"""GIC Conference CRM — local proof-of-concept. No third-party Python packages required.
Bind to loopback only. Not authenticated or suitable for hosting on a public network.
"""
import argparse, csv, io, json, os, re, sqlite3, sys, html, pathlib
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

BASE = pathlib.Path(__file__).resolve().parent
DB = pathlib.Path(os.environ.get('GIC_CRM_DB', str(BASE/'gic_demo.sqlite')))
ENTITY = {
 'companies': ('Companies','companies',['name','website','industry','country','tier','owner','source','notes']),
 'contacts': ('Contacts','contacts',['first_name','last_name','company_id','job_title','seniority','department','email','phone','linkedin_url','contact_source','verified_at','data_basis','privacy_notice_date','do_not_contact','notes']),
 'events': ('Conferences','events',['code','name','series_id','theme','event_date','city','status','delegate_goal','sponsor_goal','currency','notes']),
 'linkedin_accounts': ('LinkedIn Accounts','linkedin_accounts',['label','owner','is_active','notes']),
 'target_companies': ('Event Target Companies','target_companies',['event_id','company_id','priority','segment','owner','notes']),
 'connections': ('Connection Records','connections',['contact_id','account_id','status','connected_on','last_checked','source']),
 'event_contacts': ('Event Audiences','event_contacts',['event_id','contact_id','track','stage','score','owner']),
 'campaigns': ('Outreach Campaigns','campaigns',['event_id','name','channel','audience','status','owner','start_date','end_date']),
 'outreach': ('Outreach Log','outreach',['event_id','contact_id','account_id','campaign_id','channel','action','status','activity_date','next_followup','owner','notes']),
 'tasks': ('Follow-up Tasks','tasks',['event_id','contact_id','company_id','title','owner','priority','due_date','status','notes']),
 'delegates': ('Delegate Registrations','delegates',['event_id','contact_id','ticket_type','registration_status','registered_on','ticket_value','attended']),
 'speaker_invitations': ('Speaker Invitations','speaker_invitations',['event_id','contact_id','topic','status','invited_on','confirmed_on','owner']),
 'sponsor_opportunities': ('Sponsorship Pipeline','sponsor_opportunities',['event_id','company_id','contact_id','package','stage','value','probability','target_close','owner','notes']),
 'suppressions': ('Opt-outs & Suppressions','suppressions',['contact_id','channel','reason','suppressed_on']),
 'templates': ('Message Templates','templates',['name','channel','category','body','active']),
 'event_series': ('Conference Families','event_series',['name','division','audience','first_documented_year','website','description','owner']),
 'research_interviews': ('Audience Research','research_interviews',['event_id','organisation','interviewee_contact_id','research_topic','challenge','desired_takeaway','priority','programme_decision','status','interview_date','owner','notes']),
 'agenda_sessions': ('Agenda & Case Studies','agenda_sessions',['event_id','session_title','theme','session_format','audience_problem','takeaway','speaker_contact_id','session_time','stage','owner','notes']),
 'speaker_briefings': ('Faculty Briefings','speaker_briefings',['event_id','contact_id','session_id','case_study_focus','prep_status','briefing_date','slides_due','slides_received','consent_to_share','owner','notes']),
 'partner_objectives': ('Event Partner ROI','partner_objectives',['event_id','company_id','opportunity_id','activation_type','lead_goal','meetings_goal','meetings_delivered','leads_reported','satisfaction_score','roi_notes','owner']),
 'delegate_objectives': ('Delegate Goals','delegate_objectives',['event_id','contact_id','goal','sessions_interest','peer_matching_interest','achieved','action_points']),
 'networking_appointments': ('One-to-One Meetings','networking_appointments',['event_id','attendee_a','attendee_b','purpose','session_time','status','followup_outcome','notes']),
 'event_feedback': ('Event Feedback','event_feedback',['event_id','contact_id','respondent_role','satisfaction','useful_sessions','improvement_area','return_interest','followup_action','feedback_date']),
}
VIEWS = {
 'coverage': ('Event Company Coverage','v_event_coverage'),
 'matches': ('Matched LinkedIn Connections','v_matching_connections'),
 'uncovered': ('Uncovered Target Companies','v_uncovered_companies'),
 'duplicates': ('Potential Duplicate Contacts','v_duplicate_contacts'),
 'forecast': ('Sponsorship Forecast','v_sponsor_forecast'),
 'missing_roles': ('Missing Job Titles','v_job_title_queue'),
 'ready': ('Ready for Manual Outreach','v_outreach_ready'),
 'partner_value': ('Partner Value & ROI','v_partner_value'),
 'repeat_delegates': ('Repeat Delegates','v_repeat_delegates'),
}
ENUMS={
 'tier':['A','B','C'],'priority':['Low','Medium','High','Urgent'], 'status':[],
 'seniority':['C-suite','VP','Director','Head','Manager','Individual contributor','Other'],
 'track':['Delegate','Sponsor','Speaker','Exhibitor','Partner'],
 'data_basis':['Review needed','Legitimate interests','Consent','Other'],
 'channel':['LinkedIn','Email','Phone','Other','All'],
 'registration_status':['Interested','Invited','Registered','Cancelled','Waitlisted'],
 'action':['Connection request','Message','Follow-up','Email','Call','Meeting'],
 'stage':['New','Qualified','Invited','Engaged','Prospecting','Proposal','Negotiation','Won','Lost'],
 'session_format':['Practitioner case study','Panel','Workshop','Interview','Debate','Clinic','Keynote'], 'prep_status':['Not started','Briefing scheduled','Briefed','Slides received','Approved'], 'achieved':['Not assessed','Partially','Yes','No'], 'return_interest':['Yes','Maybe','No'], 'respondent_role':['Delegate','Speaker','Event partner','Exhibitor'], 'probability':None, 'attended':['0','1'], 'is_active':['0','1'], 'do_not_contact':['0','1'],'active':['0','1'],
}
ENTITY_ENUMS = {
 ('connections','status'):['Connected','Pending','Not connected','Removed'],
 ('outreach','status'):['Draft','Sent','Replied','No reply','Bounced','Closed'],
 ('tasks','status'):['Open','In progress','Done','Cancelled'],
 ('events','status'):['Planning','Marketing','Registration open','Completed','Cancelled'],
 ('speaker_invitations','status'):['Prospect','Invited','Confirmed','Declined','Withdrawn'],
 ('sponsor_opportunities','stage'):['Prospecting','Qualified','Proposal','Negotiation','Won','Lost'],
 ('campaigns','status'):['Draft','Active','Paused','Completed'],
 ('event_contacts','stage'):['New','Qualified','Invited','Engaged','Converted','Closed'],
 ('research_interviews','status'):['Researching','Interviewed','Completed','Rejected'],
 ('agenda_sessions','stage'):['Proposed','In development','Confirmed','Delivered','Cancelled'],
 ('networking_appointments','status'):['Requested','Confirmed','Completed','Cancelled'],
}
FOREIGN={'company_id':'companies','contact_id':'contacts','event_id':'events',
         'account_id':'linkedin_accounts','campaign_id':'campaigns','series_id':'event_series','session_id':'agenda_sessions','opportunity_id':'sponsor_opportunities','interviewee_contact_id':'contacts','speaker_contact_id':'contacts','attendee_a':'contacts','attendee_b':'contacts'}
NUMERIC={'score','first_documented_year','lead_goal','leads_reported','meetings_goal','meetings_delivered','satisfaction','satisfaction_score','delegate_goal','sponsor_goal','ticket_value','value','probability','attended','do_not_contact','active','is_active'}

def conn():
 c=sqlite3.connect(DB, timeout=12)
 c.row_factory=sqlite3.Row
 c.execute('PRAGMA foreign_keys=ON')
 c.execute('PRAGMA busy_timeout=12000')
 return c

def norm(s): return re.sub(r'\s+',' ',str(s or '').strip().lower())
def getval(rec,*keys):
 d={norm(k).replace('_',' ').replace('-',' '):v for k,v in rec.items()}
 for k in keys:
  v=d.get(norm(k).replace('_',' ').replace('-',' '))
  if v is not None and str(v).strip(): return str(v).strip()
 return ''

def upsert_company(c,name, source='Import', **kw):
 name=name.strip()
 if not name: raise ValueError('Missing company name')
 norm_name=norm(name)
 c.execute('INSERT INTO companies(name,norm_name,source) VALUES(?,?,?) ON CONFLICT(norm_name) DO NOTHING',(name,norm_name,source))
 result=c.execute('SELECT id FROM companies WHERE norm_name=?',(norm_name,)).fetchone()
 for field in ('industry','website','country'):
  if kw.get(field): c.execute(f'UPDATE companies SET {field}=? WHERE id=?',(kw[field],result['id']))
 return result['id']

def upsert_contact(c,first,last,company_id,title='',url='',email='',source='Imported CSV'):
 if not first or not last: raise ValueError('Missing first or last name')
 row=None
 if url:
  row=c.execute('SELECT id FROM contacts WHERE LOWER(linkedin_url)=LOWER(?)',(url,)).fetchone()
 if row is None:
  row=c.execute('SELECT id FROM contacts WHERE LOWER(first_name)=LOWER(?) AND LOWER(last_name)=LOWER(?) AND company_id=? ORDER BY id LIMIT 1',(first,last,company_id)).fetchone()
 if row:
  existing=c.execute('SELECT company_id FROM contacts WHERE id=?',(row['id'],)).fetchone()
  if existing and existing['company_id']!=company_id: raise ValueError('Existing LinkedIn profile or contact name has a different company. Verify job move before updating the contact manually')
  c.execute('UPDATE contacts SET job_title=CASE WHEN ?<>\'\' THEN ? ELSE job_title END, linkedin_url=CASE WHEN ?<>\'\' AND (linkedin_url IS NULL OR linkedin_url=\'\') THEN ? ELSE linkedin_url END, email=CASE WHEN ?<>\'\' AND (email IS NULL OR email=\'\') THEN ? ELSE email END WHERE id=?',(title,title,url,url,email,email,row['id']))
  return row['id'],False
 c.execute('INSERT INTO contacts(first_name,last_name,company_id,job_title,linkedin_url,email,contact_source,data_basis) VALUES(?,?,?,?,?,?,?,?)',(first,last,company_id,title,url or None,email or None,source,'Review needed'))
 return c.execute('SELECT last_insert_rowid()').fetchone()[0],True

def import_csv(c,payload):
 kind=payload.get('type')
 if kind not in ('companies','contacts','connections','targets','history'): raise ValueError('Select a supported import type')
 content=payload.get('csv','')
 if len(content)>8_000_000: raise ValueError('CSV exceeds 8 MB limit for this local prototype')
 rows=csv.DictReader(io.StringIO(content.lstrip('\ufeff')))
 if not rows.fieldnames: raise ValueError('CSV has no header row')
 account=int(payload.get('account_id') or 0)
 event=int(payload.get('event_id') or 0)
 if kind=='connections' and not c.execute('SELECT 1 FROM linkedin_accounts WHERE id=?',(account,)).fetchone(): raise ValueError('Select a LinkedIn account')
 if kind=='targets' and not c.execute('SELECT 1 FROM events WHERE id=?',(event,)).fetchone(): raise ValueError('Select a conference')
 added=0; updated=0; rejected=0; errors=[]
 for no,r in enumerate(rows,start=2):
  if not any(str(x or '').strip() for x in r.values()): continue
  try:
   if kind=='history':
    series=getval(r,'series','conference family'); title=getval(r,'title','conference'); yearstr=getval(r,'year')
    source_url=getval(r,'source url','source_url','url'); event_date=getval(r,'date','event date')
    if not series or not title or not yearstr: raise ValueError('History import requires Series, Title, Year')
    yr=int(yearstr)
    if yr<2010 or yr>2100: raise ValueError('Year must be from 2010 to 2100')
    if not source_url.startswith(('https://','http://')): raise ValueError('Public source URL required')
    exists=c.execute('SELECT 1 FROM historical_editions WHERE LOWER(title)=LOWER(?) AND year=?',(title,yr)).fetchone()
    if exists:
     updated+=1;continue
    c.execute('INSERT INTO historical_editions(series,title,year,event_date,city,sector,format,evidence_status,source_url,source_notes) VALUES(?,?,?,?,?,?,?,?,?,?)',
     (series,title,yr,event_date or None,getval(r,'city'),getval(r,'sector'),getval(r,'format'),
      'CSV import — needs review',source_url,getval(r,'notes')))
    c.execute('INSERT OR IGNORE INTO event_series(name,division,description) VALUES(?,?,?)',(series,getval(r,'sector'),'Imported; verify the whole conference series history'))
    added+=1;continue
   company=getval(r,'company','company name','organisation','organization','account name','name')
   if kind=='companies':
    if not company: raise ValueError('Company missing')
    exists=c.execute('SELECT 1 FROM companies WHERE norm_name=?',(norm(company),)).fetchone()
    upsert_company(c,company,'CSV import',industry=getval(r,'industry','sector'),website=getval(r,'website','domain'))
    updated+=bool(exists);added+=not bool(exists)
   elif kind=='targets':
    if not company: raise ValueError('Company missing')
    cid=upsert_company(c,company,'Target list')
    cur=c.execute('INSERT INTO target_companies(event_id,company_id,priority,segment) VALUES(?,?,?,?) ON CONFLICT(event_id,company_id) DO UPDATE SET priority=excluded.priority, segment=excluded.segment',(event,cid,getval(r,'priority') or 'Medium',getval(r,'segment','industry')))
    added+=1
   else:
    if not company: raise ValueError('Company missing')
    first=getval(r,'first name','firstname','first_name')
    last=getval(r,'last name','lastname','last_name')
    if not first or not last:
     full=getval(r,'full name','name')
     bits=full.split()
     if len(bits)>1: first=' '.join(bits[:-1]); last=bits[-1]
    cid=upsert_company(c,company,'LinkedIn connection export' if kind=='connections' else 'Contact CSV')
    contact_id,created=upsert_contact(c,first,last,cid,getval(r,'position','job title','title','role'),getval(r,'url','public profile url','linkedin url','linkedin profile','profile url'),getval(r,'email address','email'),'LinkedIn export' if kind=='connections' else 'Contact CSV')
    if kind=='connections':
     status=getval(r,'status','connection status') or 'Connected'
     if status not in ('Connected','Pending','Not connected','Removed'): status='Connected'
     c.execute('INSERT INTO connections(contact_id,account_id,status,connected_on) VALUES(?,?,?,?) ON CONFLICT(contact_id,account_id) DO UPDATE SET status=excluded.status,connected_on=COALESCE(excluded.connected_on,connections.connected_on)',(contact_id,account,status,getval(r,'connected on','connected date','connection date') or None))
    added+=created;updated+=not created
  except Exception as exc:
   rejected+=1
   if len(errors)<8: errors.append(f'CSV row {no}: {exc}')
 c.execute('INSERT INTO import_log(source,entity,inserted,updated,rejected,notes) VALUES(?,?,?,?,?,?)',('User CSV',kind,added,updated,rejected,'; '.join(errors)))
 c.commit()
 return {'imported':added,'updated':updated,'rejected':rejected,'errors':errors}


def jsonify(value): return json.dumps(value,ensure_ascii=False,default=str).encode('utf-8')
def to_rows(rows): return [dict(r) for r in rows]

def dashboard(c,event_id):
 stats={}
 for key,query,args in [
   ('companies','SELECT COUNT(*) FROM companies',()),('contacts','SELECT COUNT(*) FROM contacts',()),
   ('events','SELECT COUNT(*) FROM events',()),('total_connections',"SELECT COUNT(*) FROM connections WHERE status='Connected'",()),
   ('targets','SELECT COUNT(*) FROM target_companies WHERE event_id=?',(event_id,)),
   ('active_campaigns',"SELECT COUNT(*) FROM campaigns WHERE event_id=? AND status='Active'",(event_id,)),
   ('interviews','SELECT COUNT(*) FROM research_interviews WHERE event_id=?',(event_id,)),
   ('sessions','SELECT COUNT(*) FROM agenda_sessions WHERE event_id=?',(event_id,)),
   ('briefed',"SELECT COUNT(*) FROM speaker_briefings WHERE event_id=? AND prep_status IN ('Briefed','Slides received','Approved')",(event_id,)),
   ('meetings','SELECT COUNT(*) FROM networking_appointments WHERE event_id=?',(event_id,)),
   ('partner_activations','SELECT COUNT(*) FROM partner_objectives WHERE event_id=?',(event_id,)),
   ('audience_memberships','SELECT COUNT(*) FROM event_contacts WHERE event_id=?',(event_id,)),
   ('covered',"SELECT COUNT(*) FROM v_event_coverage WHERE event_id=? AND coverage='Covered'",(event_id,)),
   ('matched_people','SELECT COUNT(DISTINCT contact_id) FROM v_matching_connections WHERE event_id=?',(event_id,)),
   ('registered',"SELECT COUNT(*) FROM delegates WHERE event_id=? AND registration_status='Registered'",(event_id,)),
   ('confirmed_speakers',"SELECT COUNT(*) FROM speaker_invitations WHERE event_id=? AND status='Confirmed'",(event_id,)),
   ('due_tasks',"SELECT COUNT(*) FROM tasks WHERE status NOT IN ('Done','Cancelled') AND due_date<=DATE('now') AND (event_id=? OR event_id IS NULL)",(event_id,)),
   ('due_followups',"SELECT COUNT(*) FROM outreach WHERE next_followup<=DATE('now') AND status NOT IN ('Closed') AND event_id=?",(event_id,)),
   ('suppressed','SELECT COUNT(DISTINCT contact_id) FROM suppressions',()),
   ('optouts','SELECT COUNT(*) FROM contacts WHERE do_not_contact=1',()),
   ('sponsor_won',"SELECT COALESCE(SUM(value),0) FROM sponsor_opportunities WHERE event_id=? AND stage='Won'",(event_id,)),
   ('sponsor_weighted',"SELECT COALESCE(SUM(value*probability/100.0),0) FROM sponsor_opportunities WHERE event_id=? AND stage NOT IN ('Won','Lost')",(event_id,))
  ]: stats[key]=c.execute(query,args).fetchone()[0]
 stats['coverage_percent']=round(100*stats['covered']/stats['targets'],1) if stats['targets'] else 0
 stats['by_account']=to_rows(c.execute('SELECT a.label, COUNT(DISTINCT cn.contact_id) AS people FROM connections cn JOIN linkedin_accounts a ON a.id=cn.account_id JOIN contacts p ON p.id=cn.contact_id JOIN target_companies t ON t.company_id=p.company_id AND t.event_id=? WHERE cn.status=\'Connected\' GROUP BY a.id ORDER BY people DESC',(event_id,)))
 stats['by_stage']=to_rows(c.execute('SELECT stage,COUNT(*) AS deals,ROUND(SUM(value),2) AS amount FROM sponsor_opportunities WHERE event_id=? GROUP BY stage ORDER BY deals DESC',(event_id,)))
 return stats

def portfolio(c):
 """GIC-wide conference portfolio; event targeting is only one optional activity per event."""
 events=to_rows(c.execute("""
 SELECT e.id,e.code,e.name,e.series_id,e.theme,e.event_date,e.city,e.status,
  e.delegate_goal,e.sponsor_goal,
  (SELECT COUNT(*) FROM delegates d WHERE d.event_id=e.id AND d.registration_status='Registered') AS registered,
  (SELECT COALESCE(SUM(d.ticket_value),0) FROM delegates d WHERE d.event_id=e.id AND d.registration_status='Registered') AS delegate_sales,
  (SELECT COUNT(*) FROM speaker_invitations sp WHERE sp.event_id=e.id AND sp.status='Confirmed') AS speakers_confirmed,
  (SELECT COUNT(*) FROM campaigns ca WHERE ca.event_id=e.id AND ca.status='Active') AS active_campaigns,
  (SELECT COUNT(*) FROM event_contacts au WHERE au.event_id=e.id) AS audience_memberships,
  (SELECT COUNT(*) FROM sponsor_opportunities so WHERE so.event_id=e.id AND so.stage='Won') AS sponsors_won,
  (SELECT COALESCE(SUM(so.value),0) FROM sponsor_opportunities so WHERE so.event_id=e.id AND so.stage='Won') AS sponsorship_won,
  (SELECT COALESCE(SUM(so.value*so.probability/100.0),0) FROM sponsor_opportunities so WHERE so.event_id=e.id AND so.stage NOT IN ('Won','Lost')) AS pipeline,
  (SELECT COUNT(*) FROM tasks ta WHERE ta.event_id=e.id AND ta.status NOT IN ('Done','Cancelled') AND ta.due_date<=date('now')) AS overdue_tasks,
  (SELECT COUNT(*) FROM target_companies tc WHERE tc.event_id=e.id) AS targets
 FROM events e ORDER BY CASE e.status WHEN 'Completed' THEN 2 WHEN 'Cancelled' THEN 3 ELSE 1 END,e.event_date,e.id
 """))
 return {'events':events,'totals':{'conferences':len(events),'contacts':c.execute('SELECT COUNT(*) FROM contacts').fetchone()[0], 'companies':c.execute('SELECT COUNT(*) FROM companies').fetchone()[0], 'linked_accounts':c.execute('SELECT COUNT(*) FROM linkedin_accounts').fetchone()[0], 'registrations':sum(x['registered'] for x in events), 'sponsorship_won':sum(x['sponsorship_won'] for x in events), 'active_campaigns':sum(x['active_campaigns'] for x in events)}}

def save_row(c, entity, rec):
 if entity not in ENTITY: raise ValueError('Unknown dataset')
 allowed=ENTITY[entity][2]
 values={k:v for k,v in rec.items() if k in allowed}
 if not values: raise ValueError('No editable values supplied')
 for k,v in list(values.items()):
  if v=='':values[k]=None
  if k in NUMERIC and values[k] is not None:
   try: values[k]=float(v) if k in ('value','sponsor_goal','ticket_value') else int(v)
   except ValueError: raise ValueError(f'{k}: expected a number')
 for k in values:
  if k in ('email','linkedin_url') and values[k] and len(str(values[k]))>800: raise ValueError(f'{k} too long')
 if entity=='companies':
  if not values.get('name'): raise ValueError('Company name required')
  values['norm_name']=norm(values['name'])
 if entity=='outreach' and values.get('status') in ('Sent','Replied','No reply'):
  contact_id=values.get('contact_id')
  if not contact_id and rec.get('id'):
   row=c.execute('SELECT contact_id FROM outreach WHERE id=?',(rec['id'],)).fetchone()
   contact_id=row['contact_id'] if row else None
  if contact_id:
   blocked=c.execute('SELECT do_not_contact FROM contacts WHERE id=?',(contact_id,)).fetchone()
   s=c.execute("SELECT 1 FROM suppressions WHERE contact_id=? AND channel IN ('All',?)",(contact_id,values.get('channel') or 'LinkedIn')).fetchone()
   if (blocked and blocked['do_not_contact']) or s: raise ValueError('Contact is suppressed or marked Do Not Contact; cannot log a new send')
 record_id=rec.get('id')
 if record_id:
  setters=', '.join(f'{k}=?' for k in values)
  c.execute(f'UPDATE {entity} SET {setters} WHERE id=?',list(values.values())+[record_id])
 else:
  keys=list(values)
  placeholders=','.join('?' for _ in keys)
  c.execute(f"INSERT INTO {entity}({','.join(keys)}) VALUES({placeholders})",list(values.values()))
  record_id=c.execute('SELECT last_insert_rowid()').fetchone()[0]
 c.commit()
 return {'id':record_id}

UI = r'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>GIC | Conference Intelligence CRM</title>
<style>
:root{--ink:#263346;--dark:#17253b;--green:#b28b4d;--mint:#faf2e4;--paper:#f7f7f5;--line:#e3e1db;--sub:#697487;--white:#fff;--warn:#946c21;--nav-active:#32445e;--nav-sub:#d4bc91;--table-ink:#5d482c;--link-color:#83632f;--pill-bg:#f6eddf;--pill-color:#5f482c;--hover-bg:#fbf8f2}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;color:var(--ink);background:var(--paper)}
.nav{position:fixed;left:0;top:0;bottom:0;width:240px;background:var(--dark);color:#e6f3ed;padding:19px 12px;overflow:auto}.brand{font:700 24px Georgia,serif;letter-spacing:1px;margin:5px 12px 2px}.tag{font:11px sans-serif;letter-spacing:.14em;color:#99c5b1;margin:0 12px 24px}.nav h4{font-size:10px;color:#a8c9b8;text-transform:uppercase;letter-spacing:.15em;margin:16px 12px 7px}.nav button{display:block;width:100%;text-align:left;background:transparent;border:0;padding:8px 12px;color:#e1ede7;border-radius:8px;cursor:pointer;font-size:13px}.nav button.active,.nav button:hover{background:#2d6953}.main{margin-left:240px;padding:26px 32px 60px;max-width:1800px}.mast{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:16px}.mast h1{font:600 30px Georgia,serif;margin:0}.muted{color:var(--sub)}.note{background:#fff8e8;border:1px solid #efdfb5;padding:10px 14px;border-radius:8px;color:#745b20;margin:16px 0}.toolbar{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:15px 0}button,.button{background:var(--dark);color:white;border:1px solid var(--dark);border-radius:7px;padding:9px 13px;cursor:pointer;font-size:13px}button.ghost{background:#fff;color:var(--dark);border:1px solid var(--line)}button:hover{opacity:.88}input,select,textarea{border:1px solid #cbd8d0;border-radius:7px;padding:9px 10px;font:13px sans-serif;background:white;max-width:100%}input[type=search]{width:min(430px,100%)}.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px;margin:18px 0}.card{background:white;padding:18px;border:1px solid var(--line);border-radius:12px}.card small{display:block;color:var(--sub);font-size:11px;text-transform:uppercase;letter-spacing:.05em}.card strong{display:block;font:600 27px Georgia,serif;margin-top:9px}.twocol{display:grid;grid-template-columns:1fr 1fr;gap:14px}.panel{background:white;border:1px solid var(--line);border-radius:12px;padding:16px;margin-top:14px;overflow:auto}.panel h3{margin:0 0 10px;font:600 17px Georgia,serif}.gridtable{width:100%;border-collapse:collapse;min-width:750px}.gridtable th{text-align:left;background:var(--mint);color:#315a48;font-size:11px;letter-spacing:.04em;white-space:nowrap;padding:10px 8px;position:sticky;top:0}.gridtable td{padding:9px 8px;border-bottom:1px solid #ebefeb;max-width:260px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-size:12px}.gridtable tr:hover{background:#f6faf6}.tiny{font-size:12px;color:var(--sub)}.pill{background:#e7f2ec;color:#21634d;border-radius:50px;padding:3px 8px;font-size:11px;white-space:nowrap}.pill.bad{background:#fce8e5;color:#aa3737}.pill.warn{background:#fff2dd;color:#8c672c}.meter{height:14px;border-radius:10px;background:#e1ebe3;overflow:hidden}.meter div{background:var(--green);height:100%}.menu{display:flex;align-items:center;gap:8px}.formgrid{display:grid;grid-template-columns:repeat(2,minmax(180px,1fr));gap:14px}.formgrid label{display:block;color:#52665b;font-size:12px}.formgrid label input,.formgrid label select,.formgrid label textarea{display:block;width:100%;margin-top:5px}.formgrid label.wide{grid-column:span 2}.overlay{position:fixed;inset:0;background:#071b1499;display:flex;align-items:center;justify-content:center;z-index:10;padding:25px}.modal{background:white;border-radius:14px;padding:24px;max-width:800px;width:100%;max-height:90vh;overflow:auto}.modalhead{display:flex;align-items:center;justify-content:space-between;margin-bottom:16px}.modalhead h2{font:600 24px Georgia;margin:0}.right{text-align:right}.notice{display:none;position:fixed;right:20px;bottom:20px;max-width:440px;background:#133d2f;color:white;border-radius:10px;padding:13px 18px;z-index:20;box-shadow:0 10px 30px #0003}.checkbox{width:auto!important}.blank{padding:30px;color:var(--sub);text-align:center}.mini{font-size:11px}.accent{color:#257559}.frow{display:flex;gap:8px;align-items:center;flex-wrap:wrap}.area{width:100%;min-height:125px}.link{color:#176d55;text-decoration:underline;cursor:pointer}.guide{line-height:1.7;max-width:850px}.guide code{background:#e8f3ed;padding:2px 4px;border-radius:3px} @media(max-width:800px){.nav{position:static;width:100%;height:150px}.nav button{display:inline-block;width:auto}.nav h4{display:none}.main{margin-left:0;padding:18px}.twocol{grid-template-columns:1fr}.formgrid{grid-template-columns:1fr}.formgrid label.wide{grid-column:1}}
/* The palette controls below can also be edited directly for a custom corporate theme. */
:root[data-theme="ocean-teal"]{--ink:#20334b;--dark:#14243a;--green:#078f9a;--mint:#e6f5f6;--paper:#f5f8fb;--line:#dae4ed;--sub:#677b89;--nav-active:#2d6953;--nav-sub:#a8c9b8;--table-ink:#315a48;--link-color:#176d55;--pill-bg:#e7f2ec;--pill-color:#21634d;--hover-bg:#f6faf6}
:root[data-theme="forest-ivory"]{--ink:#283f35;--dark:#173b2e;--green:#8b9c75;--mint:#eaf0e6;--paper:#f7f6f0;--line:#d8e0d4;--sub:#5d7368;--nav-active:#2f5f4b;--nav-sub:#b7cfae;--table-ink:#315646;--link-color:#2d735c;--pill-bg:#e6eee3;--pill-color:#285541;--hover-bg:#f3f8f1}
:root[data-theme="burgundy-cream"]{--ink:#48353f;--dark:#51293a;--green:#b0818b;--mint:#f8eaf0;--paper:#fbf8f5;--line:#ebdbe2;--sub:#816d7a;--nav-active:#75435a;--nav-sub:#ebc5d1;--table-ink:#713f56;--link-color:#8d445c;--pill-bg:#f6e4ed;--pill-color:#733c56;--hover-bg:#fcf5f7}
:root[data-theme="graphite-violet"]{--ink:#292a36;--dark:#272538;--green:#8075c5;--mint:#edeafb;--paper:#f7f7fb;--line:#e1deee;--sub:#737083;--nav-active:#51476e;--nav-sub:#d0c8ed;--table-ink:#51457f;--link-color:#6856a8;--pill-bg:#ece9fb;--pill-color:#544c7d;--hover-bg:#f7f5fd}
.nav .tag,.nav h4{color:var(--nav-sub)}
.nav button.active,.nav button:hover{background:var(--nav-active)}
.gridtable th{color:var(--table-ink)}
.gridtable tr:hover{background:var(--hover-bg)}
.pill:not(.bad):not(.warn){background:var(--pill-bg);color:var(--pill-color)}
.link,.accent{color:var(--link-color)}
.guide code{background:var(--mint)}
.formgrid label{color:var(--sub)}
.notice{background:var(--dark)}
.mast{flex-wrap:wrap}
.theme-picker{display:flex;align-items:center;gap:8px}
.theme-picker select{min-width:155px;background:var(--white);color:var(--ink);border-color:var(--line)}
</style></head>
<body><aside class="nav"><div class="brand">GIC</div><div class="tag">CONFERENCE INTELLIGENCE · DEMO</div><div id="navigation"></div></aside><main class="main"><div class="mast"><h1 id="title">Conference portfolio</h1><div class="menu"><label class="tiny">Conference</label><select id="eventPicker" onchange="onEventChange()"></select></div><div class="theme-picker"><label for="themePicker" class="tiny">Colours</label><select id="themePicker" onchange="setTheme(this.value)"><option value="navy-gold">Navy & gold</option><option value="ocean-teal">Ocean teal</option><option value="forest-ivory">Forest & ivory</option><option value="burgundy-cream">Burgundy & cream</option><option value="graphite-violet">Graphite & violet</option></select></div></div><div class="note">LOCAL PROTOTYPE · Contains fictional sample records. No login, team permissions or encrypted storage. Do not use with real GIC personal data until approved and secured.</div><div id="content"></div></main><div id="modalTarget"></div><div id="toast" class="notice"></div>
<script>

function setTheme(theme){
  const allowed=['navy-gold','ocean-teal','forest-ivory','burgundy-cream','graphite-violet'];
  if(!allowed.includes(theme)) theme='navy-gold';
  document.documentElement.setAttribute('data-theme',theme);
  const picker=document.getElementById('themePicker');if(picker)picker.value=theme;
  try{localStorage.setItem('gic_crm_theme',theme)}catch(e){}
}
function loadTheme(){
  let theme='navy-gold';
  try{theme=localStorage.getItem('gic_crm_theme')||theme}catch(e){}
  setTheme(theme);
}
loadTheme();
let state={page:'portfolio',event_id:1,rows:[],schema:{},options:{},pendingEdit:null};
const groups=[['GIC HERITAGE & PORTFOLIO',[['portfolio','Conference portfolio'],['history','Documented GIC editions'],['event_series','Conference families'],['events','Manage conferences']]],['RESEARCH & PROGRAMME',[['dashboard','Conference performance'],['research_interviews','Audience research'],['agenda_sessions','Agenda & case studies'],['speaker_invitations','Speaker recruitment'],['speaker_briefings','Faculty briefings']]],['DELEGATE EXPERIENCE',[['event_contacts','Event audiences'],['delegate_objectives','Delegate objectives'],['delegates','Delegate registrations'],['networking_appointments','One-to-one meetings'],['event_feedback','Event feedback'],['repeat_delegates','Repeat delegate insights']]],['PARTNERS & REVENUE',[['sponsor_opportunities','Partnership pipeline'],['partner_objectives','Partner objectives & ROI'],['partner_value','Partner value report'],['forecast','Partnership forecast']]],['CAMPAIGNS & OUTREACH',[['campaigns','Campaigns'],['outreach','Outreach history'],['tasks','Tasks & follow-ups'],['target_companies','Optional target-company lists'],['coverage','Company coverage'],['matches','Connected people at targets'],['uncovered','Companies without connections'],['ready','Ready for manual outreach'],['missing_roles','Verify missing job titles']]],['SHARED DIRECTORY',[['companies','Company directory'],['contacts','People directory'],['linkedin_accounts','LinkedIn accounts'],['connections','Account connections'],['duplicates','Potential duplicates']]],['TOOLS & ADMIN',[['templates','Message studio'],['suppressions','Opt-outs'],['import','CSV import'],['guide','Setup guide']]]];
const names={'history':'GIC history — documented editions','partner_value':'Event partner ROI','repeat_delegates':'Repeat delegate insights','portfolio':'All GIC conferences','coverage':'Company coverage','matches':'Existing connections at target companies','uncovered':'Target companies with no connected people','duplicates':'Potential duplicate contacts','forecast':'Sponsorship forecast','ready':'Connections ready for outreach','missing_roles':'Job-title verification queue','import':'Import approved CSV files','guide':'Getting started'};
const ent=['companies','contacts','events','linkedin_accounts','target_companies','connections','event_contacts','campaigns','outreach','tasks','delegates','speaker_invitations','sponsor_opportunities','suppressions','templates','event_series','research_interviews','agenda_sessions','speaker_briefings','partner_objectives','delegate_objectives','networking_appointments','event_feedback'];
let fields={};
function esc(v){return String(v??'').replace(/[&<>"']/g,s=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));}
function pretty(s){return String(s).replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());}
function toast(msg){let t=document.getElementById('toast'); t.textContent=msg;t.style.display='block';setTimeout(()=>t.style.display='none',5000)}
async function api(url,opt){let r=await fetch(url,opt);let v=await r.json();if(!r.ok)throw Error(v.error||'Request failed');return v;}
function nav(){document.getElementById('navigation').innerHTML=groups.map(g=>`<h4>${esc(g[0])}</h4>`+g[1].map(([id,label])=>`<button class="${state.page===id?'active':''}" onclick="go('${id}')">${esc(label)}</button>`).join('')).join('');}
async function init(){let ev=await api('/api/options');state.options=ev;let events=ev.events||[];state.event_id=events.length?events[0].id:0;showEvents();go('portfolio')}
function showEvents(){let p=document.getElementById('eventPicker');p.innerHTML=state.options.events.map(x=>`<option value="${x.id}" ${+x.id===+state.event_id?'selected':''}>${esc(x.name)}</option>`).join('')||'<option>No conferences</option>'}
function onEventChange(){state.event_id=+document.getElementById('eventPicker').value;go(state.page==='portfolio'?'dashboard':state.page)}
function go(name){state.page=name;nav();document.getElementById('title').textContent=names[name]||pretty(name);if(name==='portfolio')renderPortfolio();else if(name==='dashboard')renderDashboard();else if(name==='import')renderImport();else if(name==='guide')renderGuide();else if(name==='history')renderHistory();else if(name==='templates')renderTemplates();else renderRows()}
function fmt(n){return Number(n||0).toLocaleString('en-GB')};function money(n){return new Intl.NumberFormat('en-GB',{style:'currency',currency:'GBP',maximumFractionDigits:0}).format(Number(n||0))}
async function renderPortfolio(){let m=document.getElementById('content');m.innerHTML='<div class="panel">Loading conference portfolio…</div>';try{let v=await api('/api/portfolio');let t=v.totals;const cards=[['Conferences',t.conferences],['Total registrations',t.registrations],['Active campaigns',t.active_campaigns],['Sponsorship won',money(t.sponsorship_won)],['Company records',t.companies],['People records',t.contacts]];m.innerHTML=`<div class="panel"><h3>GIC conference portfolio · research-led since 2010</h3><p class="muted">Explore documented event history in the GIC heritage section. Each conference has its own target lists, delegate audience, speaker programme, campaigns, outreach and sponsorship pipeline. Companies, contacts and LinkedIn accounts are shared across GIC. A target-company list is optional and belongs to one conference, not the entire CRM.</p><button onclick="go('history')">Explore GIC event heritage</button> <button class="ghost" onclick="go('events')">Manage conferences</button></div><div class="cards">${cards.map(x=>`<div class="card"><small>${esc(x[0])}</small><strong>${typeof x[1]==='number'?fmt(x[1]):esc(x[1])}</strong></div>`).join('')}</div><div class="panel"><h3>Conferences and commercial performance</h3><table class="gridtable"><thead><tr><th>Conference</th><th>Date</th><th>Status</th><th>Registrations</th><th>Speakers confirmed</th><th>Active campaigns</th><th>Sponsorship won</th><th>Open pipeline</th><th>Event actions</th></tr></thead><tbody>${v.events.map(e=>`<tr><td><strong>${esc(e.name)}</strong><div class="tiny">${esc(e.theme||'')} · ${esc(e.city||'')}</div></td><td>${esc(e.event_date||'—')}</td><td>${pill(e.status)}</td><td>${fmt(e.registered)}${e.delegate_goal?' / '+fmt(e.delegate_goal):''}</td><td>${fmt(e.speakers_confirmed)}</td><td>${fmt(e.active_campaigns)}</td><td>${money(e.sponsorship_won)}</td><td>${money(e.pipeline)}</td><td><button class="ghost" onclick="selectEvent(${e.id})">Open conference</button></td></tr>`).join('')||'<tr><td colspan="9">No conferences yet. Select Manage conferences to create one.</td></tr>'}</tbody></table></div>`}catch(e){m.textContent=e.message}}
function selectEvent(id){state.event_id=id;showEvents();go('dashboard')}
async function renderDashboard(){let m=document.getElementById('content');m.innerHTML='<div class="panel">Loading…</div>';try{let v=await api('/api/dashboard?event_id='+state.event_id);let k=[['Delegate registrations',v.registered],['Confirmed speakers',v.confirmed_speakers],['Audience interviews',v.interviews],['Agenda sessions',v.sessions],['Speaker briefings complete',v.briefed],['One-to-one meetings',v.meetings],['Partner activations',v.partner_activations],['Active campaigns',v.active_campaigns],['Audience memberships',v.audience_memberships],['Sponsorship won',money(v.sponsor_won)],['Weighted open pipeline',money(v.sponsor_weighted)],['Overdue tasks',v.due_tasks],['Due follow-ups',v.due_followups],['Target companies for this event',v.targets],['Companies covered',v.covered],['Connected people at targets',v.matched_people]];m.innerHTML=`<div class="cards">${k.map(x=>`<div class="card"><small>${esc(x[0])}</small><strong>${typeof x[1]=='number'?fmt(x[1]):esc(x[1])}</strong></div>`).join('')}</div><div class="twocol"><div class="panel"><h3>Optional event-specific company targeting · ${v.coverage_percent}% covered</h3><div class="meter"><div style="width:${v.coverage_percent}%"></div></div><p class="muted">${v.covered} of ${v.targets} target companies for this conference have at least one confirmed LinkedIn connection in a tracked account. Other conferences have independent target lists.</p><button class="ghost" onclick="go('uncovered')">See uncovered companies</button></div><div class="panel"><h3>Connected people by LinkedIn account</h3>${v.by_account.length?v.by_account.map(x=>`<p>${esc(x.label)} <strong style="float:right">${fmt(x.people)}</strong></p>`).join(''):'No matched account connections yet'}</div></div><div class="panel"><h3>Conference CRM health</h3><p>${fmt(v.companies)} companies · ${fmt(v.contacts)} contacts · ${fmt(v.total_connections)} connection records · ${fmt(v.events)} conferences</p><p class="muted">${fmt(v.optouts)} contacts marked Do Not Contact · ${fmt(v.suppressed)} channel suppressions. Outreach sending is not automated.</p></div>`}catch(e){m.textContent=e.message}}
function pill(v){let s=String(v??'');if(!s)return '—';let style=/uncovered|lost|removed|declined|cancelled|not connected/i.test(s)?'bad':/pending|proposal|draft|open|invited|interested/i.test(s)?'warn':'';return `<span class="pill ${style}">${esc(s)}</span>`}
function cell(col,v){if(v===null||v==='')return '—';if(col==='status'||col==='coverage'||col==='stage'||col==='priority'||col==='registration_status')return pill(v);if(col.includes('url')&&/^https?:\/\//.test(v))return `<a class="link" href="${esc(v)}" target="_blank" rel="noopener">Open profile</a>`;if(col==='value'||col==='ticket_value'||col==='closed_value'||col==='weighted_pipeline')return money(v);return esc(String(v).slice(0,190));}
async function renderRows(){let m=document.getElementById('content'),v=state.page;let readOnly=!ent.includes(v);m.innerHTML='<div class="panel">Loading records…</div>';
 try{let q=readOnly?`/api/views/${v}?event_id=${state.event_id}`:`/api/data/${v}?event_id=${state.event_id}`;let result=await api(q);state.rows=result.rows||[];fields=Object.fromEntries((result.fields||[]).map(x=>[x.name,x]));let headers=state.rows.length?Object.keys(state.rows[0]):(result.fields||[]).map(x=>x.name);let bar=`<div class="toolbar"><input type="search" id="search" placeholder="Search displayed records…" oninput="filterRows()"/><button class="ghost" onclick="exportNow()">Export CSV</button>${readOnly?'':`<button onclick="openForm()">+ New record</button>`}<span class="muted mini" id="count"></span></div>`;let table=`<div class="panel"><div style="max-height:64vh;overflow:auto"><table class="gridtable"><thead><tr>${headers.map(h=>`<th>${esc(pretty(h))}</th>`).join('')}${readOnly?'':'<th>Manage</th>'}</tr></thead><tbody id="records"></tbody></table></div></div>`;m.innerHTML=bar+table;state.headers=headers;drawRows(state.rows);
 if(v==='matches')m.insertAdjacentHTML('afterbegin','<p class="muted">These are people already connected on tracked LinkedIn accounts AND employed by a company in the selected conference target list. Each account-person link is separate.</p>');
 if(v==='uncovered')m.insertAdjacentHTML('afterbegin','<p class="muted">Uncovered means none of the tracked LinkedIn accounts has a confirmed connection at that target company. It does NOT mean the company has no prospect contacts.</p>');
 if(v==='coverage')m.insertAdjacentHTML('afterbegin','<p class="muted">Company-level count of matching connected people, regardless of whether they have been messaged for this specific event.</p>');
 if(v==='duplicates')m.insertAdjacentHTML('afterbegin','<p class="muted">Potential matches are based on first name, last name and company. Review carefully before merging; records are not deleted automatically.</p>');
 }catch(e){m.innerHTML='<div class="panel">'+esc(e.message)+'</div>'}}
function drawRows(rows){let b=document.getElementById('records');if(!b)return;let readOnly=!ent.includes(state.page);b.innerHTML=rows.length?rows.slice(0,500).map(r=>`<tr>${state.headers.map(k=>`<td title="${esc(r[k])}">${cell(k,r[k])}</td>`).join('')}${readOnly?'':`<td><button class="ghost mini" onclick="openForm(${r.id})">Edit</button></td>`}</tr>`).join(''):`<tr><td colspan="${state.headers.length+1}" class="blank">No records found</td></tr>`;document.getElementById('count').textContent=`Showing ${Math.min(500,rows.length)} of ${rows.length} records`}
function filterRows(){let q=(document.getElementById('search')?.value||'').toLowerCase().trim();drawRows(q?state.rows.filter(x=>Object.values(x).some(v=>String(v??'').toLowerCase().includes(q))):state.rows)}
function exportNow(){let csv=[state.headers.join(',')].concat(state.rows.map(r=>state.headers.map(k=>`"${String(r[k]??'').replaceAll('"','""')}"`).join(','))).join('\r\n');let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download=`GIC_${state.page}_${new Date().toISOString().slice(0,10)}.csv`;a.click();URL.revokeObjectURL(a.href)}
function fkOptions(k,value){let source=({company_id:'companies',contact_id:'contacts',event_id:'events',account_id:'linkedin_accounts',campaign_id:'campaigns',series_id:'event_series',session_id:'agenda_sessions',opportunity_id:'sponsor_opportunities',speaker_contact_id:'contacts',interviewee_contact_id:'contacts',attendee_a:'contacts',attendee_b:'contacts'})[k];let items=state.options[source]||[];return `<option value="">— Select —</option>`+items.map(i=>`<option value="${i.id}" ${String(value??'')===String(i.id)?'selected':''}>${esc(i.name)}</option>`).join('')}
function openForm(id){let v=state.page,r=id?state.rows.find(x=>x.id===id):{},cols=(window.schemaFields?.[v]||[]);if(!cols.length){toast('Loading field details…');loadSchema().then(()=>openForm(id));return}let full=cols.map(k=>{let value=r?.[k]??(k==='event_id'?state.event_id:''),label=pretty(k),opts=state.options.enums?.[`${v}.${k}`]||state.options.enums?.[k];let control=(k.endsWith('_id')||['attendee_a','attendee_b'].includes(k))?`<select name="${k}">${fkOptions(k,value)}</select>`:opts?`<select name="${k}"><option value="">— Select —</option>${opts.map(o=>`<option value="${esc(o)}" ${String(o)===String(value)?'selected':''}>${esc(o)}</option>`).join('')}</select>`:['body','notes','challenge','desired_takeaway','programme_decision','audience_problem','takeaway','roi_notes','action_points','goal','description'].includes(k)?`<textarea name="${k}" rows="3">${esc(value)}</textarea>`:`<input name="${k}" value="${esc(value)}" ${/(date|_on|_at)$/.test(k)?'placeholder="YYYY-MM-DD"':''} />`;return `<label class="${['body','notes','challenge','desired_takeaway','programme_decision','audience_problem','takeaway','roi_notes','action_points','goal','description'].includes(k)?'wide':''}">${label}${control}</label>`}).join('');document.getElementById('modalTarget').innerHTML=`<div class="overlay" onclick="if(event.target===this)closeForm()"><div class="modal"><div class="modalhead"><h2>${id?'Edit':'Add'} ${esc(pretty(v))}</h2><button class="ghost" onclick="closeForm()">Close</button></div><form id="editForm" onsubmit="saveForm(event,${id||0})"><div class="formgrid">${full}</div><div class="toolbar"><button type="submit">Save record</button><button type="button" class="ghost" onclick="closeForm()">Cancel</button></div></form></div></div>`}
function closeForm(){document.getElementById('modalTarget').innerHTML=''}
async function loadSchema(){let s=await api('/api/schema');window.schemaFields=s.fields;state.options=await api('/api/options')}
async function saveForm(ev,id){ev.preventDefault();let f=ev.target,data={};new FormData(f).forEach((v,k)=>data[k]=v);if(id)data.id=id;try{await api('/api/data/'+state.page,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});closeForm();state.options=await api('/api/options');showEvents();toast('Record saved');go(state.page)}catch(e){toast('Unable to save: '+e.message)}}

async function renderHistory(){let m=document.getElementById('content');m.innerHTML='<div class="panel">Loading sourced archive…</div>';try{let x=await api('/api/history');state.historyRows=x.rows;let years=[...new Set(x.rows.map(r=>r.year))].sort((a,b)=>b-a);m.innerHTML=`<div class="panel"><h3>GIC conference heritage · from the 2010 founding onward</h3><p class="muted">This is a <strong>selected, sourced research sample</strong>, not a complete list of every GIC event since 2010. Earlier years have gaps where an individual event could not be independently verified. Historical records are separated from live event CRM campaigns and from fictional demo contacts.</p><p class="muted">Founding: June 2010 (Companies House). Verify dates and edition details against the linked primary or published sources before operational use.</p><div class="toolbar"><select id="historyYear" onchange="filterHistory()"><option value="">All documented years</option>${years.map(y=>`<option value="${y}">${y}</option>`).join('')}</select><input type="search" id="historySearch" oninput="filterHistory()" placeholder="Search topic, year, series…"/><button class="ghost" onclick="go('event_series')">Manage conference families</button></div><div id="historyTable"></div></div>`;filterHistory()}catch(e){m.textContent=e.message}}
function filterHistory(){let yr=document.getElementById('historyYear')?.value||'',q=(document.getElementById('historySearch')?.value||'').toLowerCase();let rows=(state.historyRows||[]).filter(r=>(!yr||String(r.year)===yr)&&(!q||Object.values(r).some(v=>String(v??'').toLowerCase().includes(q))));document.getElementById('historyTable').innerHTML=`<p class="muted">${rows.length} sourced event editions shown · 2010 founding is not an event edition</p><div style="overflow:auto"><table class="gridtable"><thead><tr><th>Year</th><th>Conference / edition</th><th>Sector</th><th>City</th><th>Evidence</th></tr></thead><tbody>${rows.map(r=>`<tr><td><strong>${esc(r.year)}</strong><div class="tiny">${esc(r.event_date)}</div></td><td><strong>${esc(r.title)}</strong><div class="tiny">${esc(r.series)}</div></td><td>${esc(r.sector)}</td><td>${esc(r.city)}</td><td><a class="link" href="${esc(r.source_url)}" target="_blank" rel="noopener">View source</a><div class="tiny">${esc(r.evidence_status)}</div></td></tr>`).join('')}</tbody></table></div>`}
function renderGuide(){document.getElementById('content').innerHTML=`<div class="panel guide"><h3>GIC conference intelligence: research, programme, delegate experience, partner ROI</h3><ol><li>Go to <strong>Conference portfolio</strong> to manage all current and planned conferences. Each conference has its own goals, audiences and sales activity.</li><li>Create or open a conference and define delegate, speaker, sponsor, exhibitor and partner audiences. Contacts and companies remain shared GIC records.</li><li>Research audience problems; convert interviews into practitioner case studies and speaker briefings. Track tailored delegate objectives, confidential one-to-one meetings and event partner objectives and ROI.</li><li>Track marketing campaigns, outreach, registrations, speaker confirmations, partnership opportunities and follow-up tasks separately for the selected event.</li><li>If your event has a target-company list (such as a 800-company campaign), import it using <strong>CSV import → Conference target companies</strong> and explicitly choose that event. This is one optional prospecting tool.</li><li>Import authorised LinkedIn account connection exports to the shared connection directory. Use the event's matching-people and uncovered-company reports only when that event has targeting data.</li><li>Use <strong>Conference portfolio</strong> for organisation-wide performance and <strong>Conference performance</strong> for the selected event.</li></ol><h3>Historical editions and conference families</h3><p>Explore a small sourced set of GIC conference editions across years. This is a public reference archive, not a full historic event import and not a claim to hold GIC internal delegate data. The operational EventPortfolio remains independent.</p><h3>Data model</h3><p>One shared company directory and one shared contact directory power many conferences. Each conference independently owns target-company lists, event audiences, campaigns, registration records, speaker invitations, sponsorship deals and outreach records. Each person may be a delegate at one event and a speaker or sponsor contact at another.</p><h3>Import formats</h3><p><code>Company, Priority, Segment</code> for OPTIONAL event targeting; <code>First Name, Last Name, Company, Position, URL, Email Address, Connected On</code> for authorised LinkedIn connections. The import does not discover data automatically.</p><h3>Compliance and deployment</h3><p>This local prototype is not an approved enterprise CRM. It has no login, multiuser access control, encrypted DB, retention scheduler or backup service. Use fictional data until authorised by GIC IT, apply ICO/UK GDPR/PECR requirements, and don't automate LinkedIn sending or scraping.</p></div>`}
function renderImport(){let m=document.getElementById('content');m.innerHTML=`<div class="panel"><h3>CSV import (upsert)</h3><p class="muted">Imports are cumulative. Company, contact and LinkedIn account records are shared across GIC. Target-company imports belong only to the selected conference. Never import a target-company file as the GIC-wide company list unless that is your intention.</p><div class="formgrid"><label>Import type<select id="importType"><option value="history">Sourced GIC conference history</option><option value="contacts">Contact master</option><option value="companies">Company master</option><option value="targets">Optional target companies for selected conference</option><option value="connections">LinkedIn account connections</option></select></label><label>Conference<select id="importEvent">${fkOptions('event_id',state.event_id)}</select></label><label>LinkedIn account<select id="importAccount">${fkOptions('account_id','')}</select></label><label>Choose CSV file<input type="file" id="csvFile" accept=".csv,text/csv" /></label></div><div class="toolbar"><button onclick="uploadCsv()">Import CSV</button><button class="ghost" onclick="downloadSample()">Get example CSV header</button></div><pre id="importResult" class="muted"></pre></div><div class="panel"><h3>Required columns</h3><p><strong>Public history:</strong> Series, Title, Year, optional Date, City, Sector, Source URL (required). Imports are marked as needing review.</p><p><strong>Target / companies:</strong> Company, optional Priority, Segment.</p><p><strong>LinkedIn account exports:</strong> First Name, Last Name, Company, Position, URL; Connected On optional. The source export is used, not scraped.</p><p>Data provenance is tagged on import. Verify job titles and use approved data handling procedures before storing real contacts.</p></div>`}
function downloadSample(){let k=document.getElementById('importType').value;let s=k==='history'?'Series,Title,Year,Date,City,Sector,Source URL,Notes\nFictional Example Series,Fictional Example Conference,2024,2024-02-01,London,Finance,https://example.org,Review needed':k==='targets'?'Company,Priority,Segment\nFictional Example Ltd,High,Finance':k==='companies'?'Company,Industry,Website\nFictional Example Ltd,Finance,': 'First Name,Last Name,Company,Position,URL,Email Address,Connected On\nExample,Person,Fictional Example Ltd,Director,,,';let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([s],{type:'text/csv'}));a.download=`GIC_${k}_example.csv`;a.click();URL.revokeObjectURL(a.href)}
async function uploadCsv(){let f=document.getElementById('csvFile').files[0];if(!f){toast('Choose a CSV file');return}let s=await f.text();let payload={type:document.getElementById('importType').value,csv:s,event_id:document.getElementById('importEvent').value,account_id:document.getElementById('importAccount').value};try{let r=await api('/api/import',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});document.getElementById('importResult').textContent=JSON.stringify(r,null,2);state.options=await api('/api/options');showEvents();toast('Import complete; review the totals and rejected rows')}catch(e){toast(e.message)}}
async function renderTemplates(){let m=document.getElementById('content');let t=await api('/api/data/templates');let ev=(state.options.events||[]).find(x=>x.id===state.event_id);m.innerHTML=`<div class="panel"><h3>Message studio — prepare, review and copy</h3><p class="muted">Generate a personalised draft. Sending always remains manual within LinkedIn or the approved email client.</p><div class="formgrid"><label>Template<select id="templatePick" onchange="generateMessage()">${t.rows.map(x=>`<option value="${x.id}">${esc(x.name)}</option>`).join('')}</select></label><label>Contact<select id="templateContact" onchange="generateMessage()">${fkOptions('contact_id','')}</select></label></div><p class="tiny muted">Placeholders: {first_name}, {last_name}, {company}, {event_name}, {job_title}.</p><textarea class="area" id="draft" placeholder="Select a contact and template"></textarea><div class="toolbar"><button onclick="copyDraft()">Copy draft</button><button class="ghost" onclick="openContactProfile()">Open LinkedIn profile</button><button class="ghost" onclick="openForm()">Manage templates</button></div></div>`;state.templates=t.rows;document.getElementById('templateContact').value=state.options.contacts?.[0]?.id||'';generateMessage()}
async function generateMessage(){let tid=+document.getElementById('templatePick').value,cid=+document.getElementById('templateContact').value;let t=state.templates.find(x=>x.id===tid),r=await api('/api/contact-detail?id='+cid);state.messageContact=r;let ev=(state.options.events||[]).find(x=>x.id===state.event_id);let map={first_name:r.first_name||'',last_name:r.last_name||'',company:r.company||'',job_title:r.job_title||'',event_name:ev?.name||''};let body=t?.body||'';for(let [k,v] of Object.entries(map))body=body.split('{'+k+'}').join(v);document.getElementById('draft').value=body}
function copyDraft(){let field=document.getElementById('draft');if(field)navigator.clipboard.writeText(field.value).then(()=>toast('Draft copied')).catch(()=>{field.select();toast('Select and copy the draft manually')})}
function openContactProfile(){let u=state.messageContact?.linkedin_url;if(u&&/^https:\/\//.test(u))window.open(u,'_blank','noopener');else toast('This contact has no LinkedIn URL stored')}
init().then(loadSchema).catch(e=>toast('Startup issue: '+e.message));
</script></body></html>'''

class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args): return
 def send(self,code,content,ctype='application/json; charset=utf-8'):
  self.send_response(code);self.send_header('Content-Type',ctype);self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(content)));self.send_header('X-Content-Type-Options','nosniff');self.end_headers();self.wfile.write(content)
 def do_GET(self):
  q=urlparse(self.path); a=q.path; params=parse_qs(q.query)
  if a=='/': return self.send(200,UI.encode('utf-8'),'text/html; charset=utf-8')
  try:
   with conn() as c:
    if a=='/api/schema': return self.send(200,jsonify({'fields':{k:v[2] for k,v in ENTITY.items()}}))
    if a=='/api/options':
     data={}
     label={'companies':'name','events':'name','linkedin_accounts':'label','campaigns':'name','event_series':'name','agenda_sessions':'session_title','sponsor_opportunities':'package'}
     for table in ('companies','contacts','events','linkedin_accounts','campaigns','agenda_sessions','sponsor_opportunities','event_series'):
      if table=='contacts':
       data[table]=to_rows(c.execute("SELECT p.id, p.first_name||' '||p.last_name||' · '||c.name AS name FROM contacts p JOIN companies c ON c.id=p.company_id ORDER BY p.last_name,p.first_name LIMIT 3000"))
      else: data[table]=to_rows(c.execute(f'SELECT id,{label[table]} AS name FROM {table} ORDER BY id DESC LIMIT 3000'))
     data['enums']={**ENUMS,**{f'{k}.{f}':v for (k,f),v in ENTITY_ENUMS.items()}}
     return self.send(200,jsonify(data))
    if a=='/api/history': return self.send(200,jsonify({'rows':to_rows(c.execute('SELECT * FROM v_gic_history')),'total':c.execute('SELECT COUNT(*) FROM historical_editions').fetchone()[0]}))
    if a=='/api/portfolio': return self.send(200,jsonify(portfolio(c)))
    if a=='/api/dashboard': return self.send(200,jsonify(dashboard(c,int(params.get('event_id',['0'])[0]))))
    if a=='/api/contact-detail':
     id=int(params.get('id',['0'])[0]);v=c.execute('SELECT p.*,c.name company FROM contacts p JOIN companies c ON p.company_id=c.id WHERE p.id=?',(id,)).fetchone()
     return self.send(200,jsonify(dict(v) if v else {}))
    if a.startswith('/api/data/'):
     entity=a.rsplit('/',1)[1]
     if entity not in ENTITY: raise ValueError('Unknown dataset')
     event_scoped={'target_companies','event_contacts','campaigns','outreach','tasks','delegates','speaker_invitations','sponsor_opportunities','research_interviews','agenda_sessions','speaker_briefings','partner_objectives','delegate_objectives','networking_appointments','event_feedback'}
     selected_event=int(params.get('event_id',['0'])[0])
     if entity in event_scoped and selected_event>0:
      rows=to_rows(c.execute(f'SELECT * FROM {entity} WHERE event_id=? ORDER BY id DESC LIMIT 3000',(selected_event,)))
     else: rows=to_rows(c.execute(f'SELECT * FROM {entity} ORDER BY id DESC LIMIT 3000'))
     meta=to_rows(c.execute(f'PRAGMA table_info({entity})'))
     return self.send(200,jsonify({'rows':rows,'fields':meta}))
    if a.startswith('/api/views/'):
     key=a.rsplit('/',1)[1]
     if key not in VIEWS: raise ValueError('Unknown report')
     view=VIEWS[key][1]
     if key=='duplicates': rows=c.execute(f'SELECT * FROM {view} LIMIT 500')
     else: rows=c.execute(f'SELECT * FROM {view} WHERE event_id=? LIMIT 3000',(int(params.get('event_id',['0'])[0]),))
     return self.send(200,jsonify({'rows':to_rows(rows)}))
    return self.send(404,jsonify({'error':'Page not found'}))
  except Exception as exc: return self.send(400,jsonify({'error':str(exc)}))
 def do_POST(self):
  a=urlparse(self.path).path
  try:
   length=int(self.headers.get('Content-Length','0'))
   if length>9_000_000: raise ValueError('Request exceeds allowed size')
   rec=json.loads(self.rfile.read(length))
   with conn() as c:
    if a=='/api/import': result=import_csv(c,rec)
    elif a.startswith('/api/data/'):
     entity=a.rsplit('/',1)[1]
     result=save_row(c,entity,rec)
    else: return self.send(404,jsonify({'error':'Not found'}))
   return self.send(200,jsonify(result))
  except (ValueError,sqlite3.Error,KeyError) as exc: return self.send(400,jsonify({'error':str(exc)}))
  except Exception as exc: return self.send(500,jsonify({'error':str(exc)}))

if __name__=='__main__':
 p=argparse.ArgumentParser(description='GIC local Conference CRM prototype; use fictional data only until security approval')
 p.add_argument('--fresh',action='store_true',help='Create and open an empty, separate gic_live.sqlite database')
 p.add_argument('--port',type=int,default=8765)
 args=p.parse_args()
 if args.fresh:
  DB=BASE/'gic_live.sqlite'
  if not DB.exists():
   with conn() as c: c.executescript((BASE/'schema.sql').read_text())
 if not DB.exists():
  print('Missing DB. Run: python3 seed_demo.py'); sys.exit(1)
 server=ThreadingHTTPServer(('127.0.0.1',args.port),Handler)
 print(f'GIC Conference CRM (local only) → http://127.0.0.1:{args.port}')
 print('Press Ctrl+C to stop. This prototype has no authentication. Do not expose it to the internet.')
 try: server.serve_forever()
 except KeyboardInterrupt: pass
 finally: server.server_close()
