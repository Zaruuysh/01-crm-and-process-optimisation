"""Exercise the CRM prototype in an isolated, disposable folder."""
import json
import pathlib
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from urllib.request import urlopen, Request

ROOT = pathlib.Path(__file__).resolve().parents[1]

class DemoTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.path = pathlib.Path(cls.tmp.name)
        for name in ('app.py', 'schema.sql', 'seed_demo.py', 'GIC_Public_Conference_Archive_Sample.csv'):
            shutil.copy2(ROOT / name, cls.path / name)
        subprocess.run([sys.executable, 'seed_demo.py'], cwd=cls.path, check=True, capture_output=True)
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0))
            port = s.getsockname()[1]
        cls.base = f'http://127.0.0.1:{port}'
        cls.server = subprocess.Popen([sys.executable, 'app.py', '--port', str(port)], cwd=cls.path, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        def stop():
            cls.server.terminate()
            cls.server.wait(timeout=5)
        cls.addClassCleanup(stop)
        for _ in range(80):
            try:
                cls.get('/api/options')
                break
            except OSError:
                time.sleep(.05)
        else:
            raise RuntimeError('Local demo server did not start')

    @classmethod
    def get(cls, path):
        with urlopen(cls.base + path, timeout=5) as r:
            return json.load(r)

    @classmethod
    def post(cls, path, data):
        request = Request(cls.base + path, data=json.dumps(data).encode(), headers={'Content-Type':'application/json'}, method='POST')
        with urlopen(request, timeout=5) as r:
            return json.load(r)

    def test_database_integrity(self):
        with sqlite3.connect(self.path / 'gic_demo.sqlite') as c:
            self.assertEqual(c.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
            self.assertEqual(c.execute('PRAGMA foreign_key_check').fetchall(), [])

    def test_home_portfolio_history(self):
        with urlopen(self.base, timeout=5) as r:
            self.assertIn(b'<html', r.read().lower())
        self.assertEqual(len(self.get('/api/portfolio')['events']), 2)
        self.assertEqual(self.get('/api/history')['total'], 18)
        self.assertEqual(len(self.get('/api/options')['contacts']), 28)

    def test_all_entity_endpoints(self):
        for entity in self.get('/api/schema')['fields']:
            with self.subTest(entity=entity):
                self.assertIn('rows', self.get('/api/data/' + entity + '?event_id=1'))

    def test_all_reports_and_dashboards(self):
        for event in (1, 2):
            self.assertGreater(self.get(f'/api/dashboard?event_id={event}')['targets'], 0)
            for report in ('coverage','matches','uncovered','duplicates','forecast','missing_roles','ready','partner_value','repeat_delegates'):
                with self.subTest(report=report, event=event):
                    self.assertIn('rows', self.get(f'/api/views/{report}?event_id={event}'))

    def test_target_import_is_event_scoped(self):
        a = self.get('/api/dashboard?event_id=1')['targets']
        b = self.get('/api/dashboard?event_id=2')['targets']
        result = self.post('/api/import', {'type':'targets','event_id':1,'csv':'Company,Priority,Segment\nFictional Test Company,High,Test\n'})
        self.assertEqual(result['rejected'], 0)
        self.assertEqual(self.get('/api/dashboard?event_id=1')['targets'], a + 1)
        self.assertEqual(self.get('/api/dashboard?event_id=2')['targets'], b)

if __name__ == '__main__':
    unittest.main()
