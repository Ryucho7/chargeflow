"""ChargeFlow의 정상 경로와 장애 경계를 검증한다."""
import sys,pathlib,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"src"))
from charge import *


class TestRules(unittest.TestCase):
    def test_link(self):
        """미확정 동안 종료와 역순 계량을 보류한다."""
        p=Station()
        self.assertEqual(p.start(False),"입차 필요")
        p.start(True)
        p.connected=False
        p.tick(15)
        self.assertEqual(p.status()["won"],0)
        self.assertEqual(p.stop(),"계량 확인 필요")
        self.assertEqual([p.reconnect(),p.reconnect()],[1800,0])
        with self.assertRaises(ValueError):p.meter(1799)
        self.assertEqual(p.status()["won"],540)

    def test_limit(self):
        """장시간 경과해도 배터리 상한을 넘지 않는다."""
        p=Station()
        p.start(True)
        p.tick(400)
        p.stop()
        self.assertEqual(p.status()["percent"],100)
        self.assertEqual(p.start(True),"시작 보류")
