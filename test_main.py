import unittest
from main import Candle, atr, bollinger, crossovers, ema, macd, rsi, sma

class TestIndicators(unittest.TestCase):
    def test_sma(self):
        self.assertEqual(sma([1,2,3,4],2),[None,1.5,2.5,3.5])
    def test_ema_seeded_with_sma(self):
        out=ema([1,2,3,4,5],3)
        self.assertEqual(out[2],2.0)
        self.assertGreater(out[-1],out[2])
    def test_rsi_all_gains_is_100(self):
        out=rsi([float(i) for i in range(1,40)],14)
        self.assertEqual(out[-1],100.0)
    def test_rsi_bounds(self):
        closes=[100+((i*7)%13)-6 for i in range(60)]
        for v in rsi(closes):
            if v is not None:
                self.assertTrue(0<=v<=100)
    def test_macd_histogram_identity(self):
        closes=[100+i*0.5+((i*3)%7) for i in range(80)]
        line,signal,hist=macd(closes)
        for m,s,h in zip(line,signal,hist):
            if None not in (m,s,h):
                self.assertAlmostEqual(h,m-s)
    def test_bollinger_ordering(self):
        closes=[100+((i*5)%11) for i in range(40)]
        upper,mid,lower=bollinger(closes)
        self.assertGreaterEqual(upper[-1],mid[-1])
        self.assertLessEqual(lower[-1],mid[-1])
    def test_atr_positive(self):
        candles=[Candle(f"d{i}",100+i,105+i,95+i,102+i) for i in range(30)]
        self.assertGreater(atr(candles)[-1],0)
    def test_crossovers(self):
        events=crossovers([1,2,3],[2,2,2],["a","b","c"])
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]["type"],"bullish")

if __name__=="__main__":
    unittest.main()
