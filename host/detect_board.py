import json,sys
from serial.tools import list_ports
ports=[p for p in list_ports.comports() if p.vid==0x0403 and p.pid==0x6010]
if len(ports)!=1:raise SystemExit('Expected one FTDI0403:6010 UART; found '+str([p.device for p in ports]))
print(ports[0].device)
