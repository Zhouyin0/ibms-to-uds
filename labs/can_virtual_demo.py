#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 python-can 的虚拟总线收发 CAN 帧,理解报文字段。

无需任何 CAN 硬件:两个 Bus 对象通过同一个虚拟通道互相收发,
模拟『诊断仪(tester) <-> ECU』的对话。

运行前: pip install python-can
"""

import sys

try:
    import can
except ImportError:
    sys.exit("缺少依赖: 请先执行  pip install python-can")

REQ_ID = 0x7E0   # 示例:诊断仪 -> ECU 的请求 ID(真实车型由 DBC/诊断规范定义)
RESP_ID = 0x7E8  # 示例:ECU -> 诊断仪的响应 ID


def describe(msg):
    print("  ID=0x{:03X}  DLC={}  数据={}".format(
        msg.arbitration_id, msg.dlc, " ".join("{:02X}".format(b) for b in msg.data)))
    print("  扩展帧={}  远程帧={}  错误帧={}".format(
        msg.is_extended_id, msg.is_remote_frame, msg.is_error_frame))


def main():
    channel = "bms-learning"
    ecu = can.Bus(interface="virtual", channel=channel)
    tester = can.Bus(interface="virtual", channel=channel)

    print("步骤 1: 诊断仪发送一条『进入扩展会话』UDS 请求 10 03")
    print("  CAN 帧里放的是 ISO-TP 单帧: 02 10 03 + 5 字节填充(经典 CAN 一帧固定 8 字节)")
    req = can.Message(
        arbitration_id=REQ_ID,
        is_extended_id=False,
        data=[0x02, 0x10, 0x03, 0x00, 0x00, 0x00, 0x00, 0x00],
    )
    tester.send(req)
    print("  发送方视角:")
    describe(req)

    rx = ecu.recv(timeout=1.0)
    print("  ECU 收到:")
    describe(rx)

    print()
    print("步骤 2: ECU 回响应 50 03(0x10 的正响应 = SID + 0x40)")
    resp = can.Message(
        arbitration_id=RESP_ID,
        is_extended_id=False,
        data=[0x03, 0x50, 0x03, 0x00, 0x32, 0x01, 0xF4, 0x00],
    )
    ecu.send(resp)
    rx2 = tester.recv(timeout=1.0)
    print("  诊断仪收到:")
    describe(rx2)

    print()
    print("步骤 3: 标准帧(11 位 ID) vs 扩展帧(29 位 ID)")
    ext = can.Message(
        arbitration_id=0x18FF1000,
        is_extended_id=True,
        data=[0x01, 0x02],
    )
    tester.send(ext)
    rx3 = ecu.recv(timeout=1.0)
    print("  扩展帧示例:")
    describe(rx3)

    print()
    print("要点回顾:")
    print("  1. 经典 CAN 一帧数据最多 8 字节,长 UDS 报文要 ISO-TP 拆包(见 docs/iso-tp.md)")
    print("  2. ID 不只是地址,更是优先级: 数值越小优先级越高,总线靠逐位无损仲裁")
    print("  3. 485 是主从轮询,CAN 是多主总线——这是两个世界最大的差别")

    ecu.shutdown()
    tester.shutdown()


if __name__ == "__main__":
    main()
