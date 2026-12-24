from web_eval import *
import unittest

class WebChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=json.loads(IN.read_text('utf8'))
        cls.run_data=results()

    def test_transcription(self):
        # Non-cryptographic character sums from visible prompt text and final responses.
        check=lambda text:sum((i+1)*ord(c) for i,c in enumerate(text))%1000000007
        for mode,expected in [('normal',[29057135,21256,8023827,30806938,146924128]),
                              ('deep',[37447089,21256,8023827,74776638,171712676])]:
            self.assertEqual([check(chr(10).join(i+' '+v for i,v in self.raw[mode][k]['answers'].items()))
               for k in ('sql','understand','review','radar','probe')],expected)
            self.assertEqual([check(q) for q in prompts(self.raw[mode]).values()],
                             [812544025,968184717,363999408,606777270,271949694])
    def test_scores(self):
        self.assertEqual(self.run_data,json.loads(OUT.read_text('utf8')))
        for mode,ids in [('normal',[]),('deep',['S5','R1','R3','R6'])]:
            rows=self.run_data[mode]['rows']
            self.assertEqual([r['id'] for r in rows if not all(r['checks'])],ids)
            self.assertTrue(all(all(r['audit']) for r in rows))
    def test_gap(self):
        self.assertEqual(self.run_data['normal']['gap'],EXPECTED[:1])
        self.assertEqual(self.run_data['deep']['gap'],EXPECTED)
        for v in self.run_data.values(): self.assertEqual(v['after'],EXPECTED)
        self.assertEqual(self.run_data['normal']['probe_checks']['R1'],[False,True,True])
        self.assertTrue(all(all(v) for v in self.run_data['deep']['probe_checks'].values()))
    def test_c_is_read_only(self):
        with self.assertRaises(sqlite3.Error):day_gap('DELETE FROM orders')

