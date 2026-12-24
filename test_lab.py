import unittest,sqlite3
from cases import query,score,cases
from run import prompt

class Lab(unittest.TestCase):
    def test_gold(self):
        expected=[[[[3]],[[6]]],[[[30]],[[47]]],[[[1]],[[3]]],[[[70]],[[79]]],
                  [[['2026-06-01',30,1],['2026-06-02',80,1]],[['2026-06-01',47,3],['2026-06-02',87,2]]],
                  [[[2]],[[3]]]]
        self.assertEqual(len({c['id'] for c in cases()}),18)
        for i,c in enumerate(cases()):
            ok,rows=score(c,c['gold'])
            self.assertTrue(all(ok))
            if i<6:self.assertEqual(rows,expected[i])
    def test_false_positive(self):
        self.assertFalse(score(cases()[0],['SELECT 3'])[0][0])
        self.assertFalse(score(cases()[0],['SELECT 3, 9'])[0][0])
    def test_read_only(self):
        for s in ['DELETE FROM orders','SELECT 1;DROP TABLE orders','SELECT * FROM sqlite_master',"SELECT randomblob(10000000)"]:
            with self.assertRaises((ValueError,sqlite3.Error)):query(s,0)
    def test_handoff(self):
        for c in cases()[6:12]:
            self.assertNotEqual(prompt(c,['A'])[0],prompt(c,['B'])[0])
            self.assertNotIn(c['draft'],prompt(c,[])[0])
            self.assertEqual(score(c,['Z',c['gold'][1]])[0],[False,True])
    def test_radar(self):
        for c in cases()[12:]:
            self.assertIn(c['options'][0 if c['gold'][2]=='A' else 1],c['q'])
            self.assertFalse(all(score(c,c['gold'][:2]+['Z'])[0]))
if __name__=='__main__':unittest.main()
