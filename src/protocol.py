"""합성 충전기와 중앙 서버가 로컬 WebSocket에서 OCPP 1.6J 메시지를 주고받는다."""
import asyncio
from datetime import datetime,timezone
from contextlib import suppress
from websockets.asyncio.server import serve
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed
from ocpp.routing import on
from ocpp.v16 import ChargePoint,call,call_result
from ocpp.v16.enums import Action,RegistrationStatus
from ocpp.v16.datatypes import IdTagInfo
from ocpp.v16.enums import AuthorizationStatus
from charge import Station


def now():
    return datetime.now(timezone.utc).isoformat()


async def validate():
    """재접속 후 같은 거래의 누적값을 두 번 보내도 증가분만 처리하는지 검증한다."""
    station=Station()
    changes=[]

    class Central(ChargePoint):
        @on(Action.boot_notification)
        async def boot(self,**kwargs):
            return call_result.BootNotification(now(),60,RegistrationStatus.accepted)

        @on(Action.start_transaction)
        async def start_charge(self,connector_id,meter_start,**kwargs):
            assert connector_id==1 and meter_start==0
            assert station.start(True)=="충전 시작"
            return call_result.StartTransaction(7,IdTagInfo(AuthorizationStatus.accepted))

        @on(Action.meter_values)
        async def values(self,meter_value,transaction_id,**kwargs):
            assert transaction_id==7 and station.running
            station.connected=True
            for row in meter_value:
                wh=int(row["sampled_value"][0]["value"])
                changes.append(station.meter(wh))
            return call_result.MeterValues()

        @on(Action.stop_transaction)
        async def finish(self,meter_stop,transaction_id,**kwargs):
            assert transaction_id==7 and meter_stop==station.confirmed
            assert station.stop()=="충전 종료"
            return call_result.StopTransaction()

    async def accept(ws):
        with suppress(ConnectionClosed):
            await Central("city",ws).start()

    async with serve(accept,"127.0.0.1",0,subprotocols=["ocpp1.6"]) as server:
        url="ws://127.0.0.1:"+str(server.sockets[0].getsockname()[1])+"/city"
        for first in (True,False):
            async with connect(url,subprotocols=["ocpp1.6"]) as ws:
                client=ChargePoint("city",ws,response_timeout=6)
                task=asyncio.create_task(client.start())
                try:
                    boot=await client.call(call.BootNotification("Mock","Flow"))
                    assert boot.status=="Accepted"
                    if first:
                        tx=await client.call(call.StartTransaction(1,"DEMO",0,now()))
                        assert tx.transaction_id==7
                        station.connected=False
                        station.tick(15)
                        assert station.stop()=="계량 확인 필요"
                    else:
                        for _ in range(2):
                            payload=[{"timestamp":now(),"sampled_value":[{"value":"1800","unit":"Wh"}]}]
                            await client.call(call.MeterValues(1,payload,7))
                        await client.call(call.StopTransaction(1800,now(),7))
                finally:
                    task.cancel()
                    with suppress(asyncio.CancelledError):
                        await task
    assert changes==[1800,0] and station.status()["won"]==540 and not station.running
    return changes
