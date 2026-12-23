import unittest, tempfile
from pathlib import Path
from app import Lab, snapshot, compare

class Checks(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.lab=Lab(self.root)
        self.file=self.root/'Watch'/'a.txt'
    def tearDown(self):
        self.lab.db.close()
        self.tmp.cleanup()
    def test_known_digest(self):
        self.file.write_bytes(b'abc')
        self.assertEqual(snapshot(self.file.parent)['a.txt'],'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')
    def test_demo(self):
        self.lab.action('Demo','start',{})
        rows=self.lab.action('Demo','simulate',{})[0]['rows']
        self.assertEqual([r['status'] for r in rows],['Modified']*2+['Missing','Added']+['Unchanged']*3)
    def test_watch_and_history(self):
        self.file.write_bytes(b'AB')
        self.lab.action('Watch','baseline',{})
        self.file.write_bytes(b'AC')
        runs=self.lab.action('Watch','scan',{})
        self.assertEqual(runs[0]['rows'][0]['status'],'Modified')
        self.assertEqual(self.file.read_bytes(),b'AC')
        self.assertEqual(len(self.lab.action('Watch','baseline',{})),3)
    def test_empty_folder(self):
        with self.assertRaises(ValueError): self.lab.action('Watch','baseline',{})
    def test_no_baseline(self):
        with self.assertRaises(ValueError): self.lab.action('Watch','scan',{})
    def test_demo_guard(self):
        self.lab.action('Demo','start',{})
        f=self.root/'Demo'/'notes.txt'
        f.write_bytes(b'personal edit')
        with self.assertRaises(ValueError): self.lab.action('Demo','simulate',{})
        self.assertEqual(f.read_bytes(),b'personal edit')
    def test_rename(self):
        self.assertEqual([x['status'] for x in compare({'a':'abc'},{'b':'abc'})],['Missing','Added'])
    def test_review(self):
        self.lab.action('Demo','start',{})
        run=self.lab.action('Demo','simulate',{})[0]
        p=dict(id=run['id'],name='notes.txt',review='Expected',note='Planned')
        self.lab.action('Demo','review',p)
        self.assertIn('Planned',[r['note'] for r in self.lab.history('Demo')[0]['rows']])
        self.lab.action('Demo','scan',{})
        with self.assertRaises(ValueError): self.lab.action('Demo','review',p)
if __name__=='__main__': unittest.main(verbosity=2)
