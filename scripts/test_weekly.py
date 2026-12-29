import unittest
from datetime import date,timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from weekly import examples,read_station,weekly


class Hindcast(unittest.TestCase):
    def test_quality_flags(self):
        with TemporaryDirectory() as folder:
            p=Path(folder)/"read.dly"
            p.write_text("USW00094728200002TMAX"+"  110   "+"   21 D "+"-9999   "*29+"\n")
            self.assertEqual(read_station(p),{date(2000,2,1):11})
            with self.assertRaises(ValueError):
                read_station(p,"USW00012839")

    def test_incomplete(self):
        day=date(2001,3,1)
        self.assertIsNone(weekly({day+timedelta(days=i):3 for i in range(6)},day))

    def test_information_boundary(self):
        target=date(2006,1,1)
        issue=target-timedelta(days=19)
        history={date(y,1,1)+timedelta(days=d):float(y-1980+d%5)
                 for y in range(1976,2007) for d in range(-32,8)}
        old=next(examples(history,2006,19))
        for t in range(30):
            history[issue+timedelta(days=t)]=-1000.
        new=next(examples(history,2006,19))
        self.assertNotEqual(old[0],new[0])
        np.testing.assert_array_equal(old[1],new[1])


if __name__=="__main__":
    unittest.main()
