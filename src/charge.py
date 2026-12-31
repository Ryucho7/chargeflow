"""전기차 누적 계량값으로 중복 과금을 방지한다. 통신 단절과 전기 공급을 구분한다."""


class Station:
    def __init__(self):
        self.connected=True
        self.running=False
        self.actual=self.confirmed=0
        self.sessions=0
        self.capacity=48000
        self.initial=12000

    def start(self,parked):
        """장부에서 주차를 확인한 차량만 모의 충전을 연다."""
        if not parked:
            return "입차 필요"
        if not self.connected or self.running or self.actual>=self.capacity-self.initial:
            return "시작 보류"
        self.sessions+=1
        self.running=True
        return "충전 시작"

    def meter(self,wh):
        """이 실습은 전체 기간에 걸쳐 증가하는 계량기를 사용한다."""
        if not self.connected or wh<self.confirmed or wh>self.actual:
            raise ValueError("계량 대조 필요")
        delta=wh-self.confirmed
        self.confirmed=wh
        return delta

    def tick(self,minutes):
        """7.2kW 가상 충전기. 네트워크가 끊겨도 현장 계량은 이어진다."""
        if minutes<0:
            raise ValueError("시간")
        if self.running:
            self.actual=min(self.capacity-self.initial,self.actual+120*minutes)
            if self.connected:
                self.meter(self.actual)

    def reconnect(self):
        self.connected=True
        return self.meter(self.actual)

    def stop(self):
        if not self.connected or self.actual!=self.confirmed:
            return "계량 확인 필요"
        if not self.running:
            return "추가 종료 없음"
        self.running=False
        return "충전 종료"

    def status(self):
        """공개 모의 요금은 kWh당 300원이다. 공장 전력 원가와 분리한다."""
        return dict(connected=self.connected,running=self.running,actual=self.actual,
                    confirmed=self.confirmed,unconfirmed=self.actual-self.confirmed,
                    percent=round((self.initial+self.actual)*100/self.capacity,1),
                    won=(self.confirmed*300+500)//1000,sessions=self.sessions)
