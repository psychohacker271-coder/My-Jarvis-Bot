import tempfile, unittest
from pathlib import Path
from nexora_cloud_state import State
class TestState(unittest.TestCase):
    def test_selection_and_history(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"state.db"
            s=State(p)
            self.assertEqual(s.selected("u","phone"),"nexora")
            s.select("u","phone","ryan")
            self.assertEqual(State(p).selected("u","phone"),"ryan")
            self.assertEqual(s.selected("u","laptop"),"nexora")
            s.append("u","ryan","user","hello")
            self.assertEqual(State(p).history("u","ryan")[0]["content"],"hello")
            self.assertEqual(s.history("u","kai"),[])
            self.assertEqual(s.history("other","ryan"),[])
            with self.assertRaises(ValueError): s.select("u","phone","bad")
if __name__=="__main__": unittest.main()
