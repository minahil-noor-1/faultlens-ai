import unittest
from app.data import CASES,EXAMPLES
from app.evaluation import TRUTH
from app.retrieval import KNOWLEDGE,knowledge
class ExpandedCorpus(unittest.TestCase):
    def test_counts_and_unique_ids(self):
        self.assertEqual(len(CASES),60)
        self.assertEqual(len(KNOWLEDGE),40)
        self.assertEqual(len(EXAMPLES),8)
        self.assertEqual(len({d['id'] for d in KNOWLEDGE}),40)
        self.assertEqual(set(CASES),set(TRUTH))
        self.assertEqual(sum(r['phase']=='late' for c in CASES.values() for r in c['records']),220)
        self.assertEqual(sum(c['benchmark'] for c in CASES.values()),5)
    def test_new_documents_retrievable(self):
        self.assertIn('KB-027',[d['id'] for d in knowledge('locker compartment assignment access code',limit=4)])
        self.assertIn('KB-030',[d['id'] for d in knowledge('contract effective date inclusive boundary invoice',limit=4)])
        self.assertIn('KB-032',[d['id'] for d in knowledge('location zone map version scanner routing',limit=4)])
if __name__=='__main__':unittest.main()
