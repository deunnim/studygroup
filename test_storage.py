"""Local regression test: python -m unittest test_storage."""
import tempfile, unittest
from datetime import datetime
from pathlib import Path
import fitz
from storage import Store, SEOUL, submission_state

class SubmissionTests(unittest.TestCase):
    def test_shared_and_late(self):
        d=fitz.open();d.new_page();pdf=d.tobytes();d.close()
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"test.sqlite3"
            writer,reader=Store(path),Store(path)
            for member,minute,second,status in [("민채",5,59,"제출 완료"),("주원",6,0,"지각"),("든님",0,0,"제출 완료")]:
                row=writer.submit("2027-01-04",member,"summary.pdf",pdf,datetime(2027,1,4,22,minute,second,tzinfo=SEOUL))
                self.assertEqual(submission_state(row,"2027-01-04"),status)
                self.assertEqual(bytes(reader.load("2027-01-04",member)["pdf"]),pdf)
            self.assertEqual(len(reader.day("2027-01-04")),3)
            row=writer.submit("2027-01-04","민채","revision.pdf",pdf,datetime(2027,1,5,0,0,tzinfo=SEOUL))
            self.assertEqual(submission_state(row,"2027-01-04"),"지각")
            self.assertNotEqual(row["first_submitted_at"],row["submitted_at"])
            with self.assertRaises(ValueError):writer.submit("2027-01-04","민채","fake.pdf",b"not pdf")
            self.assertEqual(reader.day("2027-01-04")["민채"]["filename"],"revision.pdf")
            self.assertEqual(submission_state(None,"2027-01-04",datetime(2027,1,4,22,6,tzinfo=SEOUL)),"미제출")

if __name__=="__main__":unittest.main()
