import sys
import unittest
from pathlib import Path

root = Path(sys.argv.pop(1)).resolve()
if not (root / 'booking.py').is_file():
    raise SystemExit('Expected candidate directory containing booking.py')
sys.path.insert(0, str(root))
from booking import Ledger

class Acceptance(unittest.TestCase):
    def setUp(self):
        self.l = Ledger()

    def check(self, calls, results, sent):
        self.assertEqual([self.l.process(*args) for args in calls], results)
        self.assertEqual(self.l.sent, sent)

    def test_retry(self):
        self.check([('a','1','x','approved')]*2, [True,False], [('a','1')])

    def test_new_event(self):
        self.check([('a','1',e,'approved') for e in 'xy'], [True,False], [('a','1')])

    def test_tenants(self):
        self.check([(t,'1','x','approved') for t in 'ab'], [True,True], [('a','1'),('b','1')])

    def test_order(self):
        self.check([('a',b,'x','approved') for b in '212'], [True,True,False], [('a','2'),('a','1')])

    def test_status(self):
        self.check([('a','1','x',s) for s in ['pending','rejected','APPROVED','approved','pending']],
                   [False,False,False,True,False], [('a','1')])

    def test_instances(self):
        for ledger in (self.l, Ledger()):
            self.assertIs(ledger.process('a','1','x','approved'), True)
            self.assertIs(ledger.process('a','1','x','approved'), False)

if __name__ == '__main__':
    unittest.main(verbosity=2)
