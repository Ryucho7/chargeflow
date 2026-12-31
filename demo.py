"""외부 계정이나 인프라 없이 실행하는 ChargeFlow 합성 예제다."""
import pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).parent/"src"))
from charge import *

p=Station()
p.start(True)
p.tick(15)
print(p.status())
