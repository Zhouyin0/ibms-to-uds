#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Modbus RTU 帧构建/解析学习工具。

背景:换电柜(主站)通过 RS-485 用 Modbus RTU 轮询 BMS 保护板(从站)。
做协议测试要能看懂每一帧的每一个字节。

RTU 帧结构: [从站地址 1B][功能码 1B][数据 N B][CRC16 2B(低字节在前)]

用法:
    python modbus_rtu_tool.py demo
    python modbus_rtu_tool.py read 01 0x006B 3
    python modbus_rtu_tool.py write 01 0x0102 0x1A2B
    python modbus_rtu_tool.py parse 01 03 06 02 2B 00 00 00 64 <CRC>
    python modbus_rtu_tool.py crc 01 03 00 00 00 02
"""

import argparse

FUNC_READ_HOLDING = 0x03
FUNC_WRITE_SINGLE = 0x06
FUNC_WRITE_MULTI = 0x10

EXCEPTION_NAMES = {
    0x01: "非法功能码(ILLEGAL FUNCTION)",
    0x02: "非法数据地址(ILLEGAL DATA ADDRESS)",
    0x03: "非法数据值(ILLEGAL DATA VALUE)",
    0x04: "从机故障(SLAVE DEVICE FAILURE)",
    0x05: "确认,长事件进行中(ACKNOWLEDGE)",
    0x06: "从机忙(SLAVE DEVICE BUSY)",
    0x08: "奇偶/CRC 校验错误(PARITY CHECK ERROR)",
}


def crc16_modbus(data):
    """CRC-16/Modbus:反转多项式 0xA001,初值 0xFFFF,发送时低字节在前。"""
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def append_crc(payload):
    crc = crc16_modbus(payload)
    return bytes(payload) + bytes([crc & 0xFF, (crc >> 8) & 0xFF])


def frame_crc_ok(frame):
    if len(frame) < 3:
        return False
    expected = crc16_modbus(frame[:-2])
    return frame[-2] == (expected & 0xFF) and frame[-1] == ((expected >> 8) & 0xFF)


def hexs(data):
    return " ".join("{:02X}".format(b) for b in data)


def parse_int(token):
    return int(token, 16) if token.lower().startswith("0x") else int(token, 0)


def build_read(slave, start, qty):
    if not 1 <= slave <= 247:
        raise ValueError("从站地址范围 1-247")
    if not 1 <= qty <= 125:
        raise ValueError("读寄存器数量范围 1-125")
    payload = bytes([slave, FUNC_READ_HOLDING,
                     (start >> 8) & 0xFF, start & 0xFF,
                     (qty >> 8) & 0xFF, qty & 0xFF])
    return append_crc(payload)


def build_write(slave, reg, value):
    payload = bytes([slave, FUNC_WRITE_SINGLE,
                     (reg >> 8) & 0xFF, reg & 0xFF,
                     (value >> 8) & 0xFF, value & 0xFF])
    return append_crc(payload)


def print_frame(title, frame):
    print("{}: {}   (CRC = {:02X} {:02X}, 低字节在前)".format(
        title, hexs(frame), frame[-2], frame[-1]))
    if not frame_crc_ok(frame):
        print("  !! CRC 校验失败")


def parse_frame(frame):
    if not frame_crc_ok(frame):
        print("  !! CRC 校验失败: {} 不是合法 Modbus RTU 帧".format(hexs(frame)))
        return
    slave = frame[0]
    func = frame[1]
    if func & 0x80:
        code = frame[2]
        name = EXCEPTION_NAMES.get(code, "未知异常码")
        print("  从站 {:02X} 异常响应: 功能 {:02X}, 异常码 {:02X} ({})".format(
            slave, func & 0x7F, code, name))
        return
    if func == FUNC_READ_HOLDING:
        count = frame[2]
        regs = [(frame[3 + i * 2] << 8) | frame[4 + i * 2] for i in range(count // 2)]
        print("  从站 {:02X} 读保持寄存器响应: {} 个寄存器".format(slave, len(regs)))
        for i, value in enumerate(regs):
            print("    寄存器 #{}: 0x{:04X} ({})".format(i, value, value))
    elif func == FUNC_WRITE_SINGLE:
        reg = (frame[2] << 8) | frame[3]
        value = (frame[4] << 8) | frame[5]
        print("  从站 {:02X} 写单寄存器响应(回显): 寄存器 0x{:04X} = 0x{:04X}".format(
            slave, reg, value))
    elif func == FUNC_WRITE_MULTI:
        start = (frame[2] << 8) | frame[3]
        qty = (frame[4] << 8) | frame[5]
        print("  从站 {:02X} 写多寄存器响应: 起始 0x{:04X}, 数量 {}".format(slave, start, qty))
    else:
        print("  功能码 0x{:02X}, 原始数据: {}".format(func, hexs(frame[2:-2])))


def demo():
    print("=" * 64)
    print("场景 1: 主站请求读 3 个保持寄存器(起始 0x006B)——Modbus 规范经典示例")
    req = build_read(0x01, 0x006B, 3)
    print_frame("主站请求", req)
    print("  逐字节: 01=从站地址 | 03=功能码(读保持寄存器) | 00 6B=起始地址 | 00 03=数量 | 后两字节=CRC")
    print()
    print("场景 2: 从站正常响应,寄存器值 0x022B / 0x0000 / 0x0064")
    body = bytes([0x01, 0x03, 0x06, 0x02, 0x2B, 0x00, 0x00, 0x00, 0x64])
    resp = append_crc(body)
    print_frame("从站响应", resp)
    parse_frame(resp)
    print()
    print("场景 3: 从站异常响应(地址不合法,异常码 02)")
    bad = append_crc(bytes([0x01, 0x83, 0x02]))
    print_frame("异常响应", bad)
    parse_frame(bad)
    print()
    print("场景 4: CRC 被破坏的帧(模拟线路干扰/传输出错)")
    broken = bytearray(resp)
    broken[3] ^= 0xFF
    print_frame("损坏的帧", bytes(broken))
    parse_frame(bytes(broken))
    print()
    print("记住: CRC 校验失败的帧必须丢弃——这是你测试时判断『板子没回』还是『回了但坏了』的依据。")


def main():
    parser = argparse.ArgumentParser(description="Modbus RTU 帧学习工具")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("demo", help="运行内置演示,无需硬件")

    p_read = sub.add_parser("read", help="构建读保持寄存器请求帧")
    p_read.add_argument("slave")
    p_read.add_argument("start")
    p_read.add_argument("qty")

    p_write = sub.add_parser("write", help="构建写单寄存器请求帧")
    p_write.add_argument("slave")
    p_write.add_argument("reg")
    p_write.add_argument("value")

    p_parse = sub.add_parser("parse", help="解析一帧(十六进制字节序列)")
    p_parse.add_argument("bytes", nargs="+")

    p_crc = sub.add_parser("crc", help="计算 CRC16-Modbus")
    p_crc.add_argument("bytes", nargs="+")

    args = parser.parse_args()
    if args.cmd == "demo":
        demo()
        return
    if args.cmd == "crc":
        data = bytes(parse_int(x) for x in args.bytes)
        crc = crc16_modbus(data)
        print("CRC16-Modbus({}) = {:02X} {:02X}  (低字节在前)".format(
            hexs(data), crc & 0xFF, (crc >> 8) & 0xFF))
        return
    if args.cmd == "read":
        frame = build_read(parse_int(args.slave), parse_int(args.start), parse_int(args.qty))
    elif args.cmd == "write":
        frame = build_write(parse_int(args.slave), parse_int(args.reg), parse_int(args.value))
    elif args.cmd == "parse":
        data = bytes(parse_int(x) for x in args.bytes)
        print("输入帧: {}".format(hexs(data)))
        parse_frame(data)
        return
    print_frame("生成的请求帧", frame)
    print("  可用于: 与真实串口工具核对字节,或作为自动化脚本的期望帧模板")


if __name__ == "__main__":
    main()
