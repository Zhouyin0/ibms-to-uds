#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在虚拟 CAN 总线上完整跑一遍 UDS 刷写序列 + 负响应(NRC)场景。

流程对应你以前测过的 OTA 网络升级:
    进入编程会话(0x10) -> 安全解锁(0x27) -> 写指纹(0x2E) -> 擦除(0x31)
    -> 请求下载(0x34) -> 分包传输(0x36) -> 退出传输(0x37)
    -> 校验例程(0x31) -> 复位激活(0x11)

说明:
- 所有 UDS 报文 <= 7 字节,走 ISO-TP 单帧(首字节低 4 位 = 长度)。真实刷写中
  固件块要用多帧传输,见 docs/iso-tp.md。
- 请求/响应 CAN ID 采用行业常见示例 0x7E0 / 0x7E8,真实车型由 OEM 定义。
- 目的:让你『看见字节』——每一步都打印请求与响应的十六进制和含义。
- 负响应场景是测试工程师的核心:未解锁、错序、超限,每一条都是一条真实用例。

运行前: pip install python-can
"""

import sys

try:
    import can
except ImportError:
    sys.exit("缺少依赖: 请先执行  pip install python-can")

REQ_ID = 0x7E0
RESP_ID = 0x7E8

DEFAULT_SESSION = 0x01
PROGRAMMING_SESSION = 0x02

SID_NAMES = {
    0x10: "诊断会话控制", 0x11: "ECU 复位", 0x14: "清除诊断信息",
    0x19: "读 DTC 信息", 0x22: "按 DID 读数据", 0x2E: "按 DID 写数据",
    0x27: "安全访问", 0x31: "例程控制", 0x34: "请求下载",
    0x36: "传输数据", 0x37: "请求退出传输",
}

NRC_NAMES = {
    0x11: "服务不支持", 0x12: "子功能不支持", 0x13: "长度/格式错误",
    0x22: "条件不满足", 0x24: "请求序列错误", 0x31: "请求超范围",
    0x33: "安全访问被拒", 0x35: "密钥无效", 0x36: "尝试次数超限",
    0x37: "延时未到", 0x71: "数据传输中止", 0x72: "编程失败",
    0x73: "块序号错误", 0x78: "响应待处理",
}


class DemoEcu(object):
    """一个只会刷写相关服务的极简『假 ECU』,用于理解状态机。"""

    def __init__(self):
        self.reset()

    def reset(self):
        self.session = DEFAULT_SESSION
        self.unlocked = False
        self.seed = bytes([0x01, 0x02, 0x03, 0x04])
        self.failed_keys = 0
        self.download_active = False
        self.expected_bsc = 0x01
        self.blocks = []

    @staticmethod
    def positive(sid, payload=b""):
        return bytes([sid + 0x40]) + bytes(payload)

    @staticmethod
    def negative(sid, nrc):
        return bytes([0x7F, sid, nrc])

    def handle(self, uds):
        sid = uds[0]
        if sid == 0x10:
            sub = uds[1]
            self.session = sub
            self.unlocked = False
            # 响应: SID+0x40, 子功能, P2=50ms, P2*=5s(单位 10ms)
            return self.positive(0x10, bytes([sub, 0x00, 0x32, 0x01, 0xF4]))
        if sid == 0x27:
            sub = uds[1]
            if sub == 0x05:  # 请求种子
                return self.positive(0x27, bytes([sub]) + self.seed)
            if sub == 0x06:  # 发送密钥
                if self.failed_keys >= 3:
                    return self.negative(0x27, 0x36)  # 尝试次数超限
                key = uds[2:6]
                expected = bytes(b ^ 0xA5 for b in self.seed)
                if key == expected:
                    self.unlocked = True
                    self.failed_keys = 0
                    return self.positive(0x27, bytes([sub]))
                self.failed_keys += 1
                return self.negative(0x27, 0x35)  # 密钥无效
        if sid == 0x2E:
            if not (self.session == PROGRAMMING_SESSION and self.unlocked):
                return self.negative(0x2E, 0x33)  # 安全访问被拒
            did = uds[1:3]
            return self.positive(0x2E, did)
        if sid == 0x31:
            sub = uds[1]
            routine = uds[2:4]
            if routine == bytes([0xFF, 0x00]):  # 擦除例程
                if self.session != PROGRAMMING_SESSION:
                    return self.negative(0x31, 0x22)  # 条件不满足
                return self.positive(0x31, bytes([sub]) + routine + bytes([0x00]))
            if routine == bytes([0xFF, 0x01]):  # 校验和检查例程
                if not self.blocks:
                    return self.negative(0x31, 0x22)
                return self.positive(0x31, bytes([sub]) + routine + bytes([0x00]))
            return self.negative(0x31, 0x31)  # 请求超范围
        if sid == 0x34:
            if self.session != PROGRAMMING_SESSION:
                return self.negative(0x34, 0x22)
            if not self.unlocked:
                return self.negative(0x34, 0x33)
            self.download_active = True
            self.expected_bsc = 0x01
            self.blocks = []
            # 响应 74 11 40: 块长度字段占 1 字节,最大块长 0x40(简化示例)
            return self.positive(0x34, bytes([0x11, 0x40]))
        if sid == 0x36:
            if not self.download_active:
                return self.negative(0x36, 0x24)  # 请求序列错误
            bsc = uds[1]
            if bsc != self.expected_bsc:
                return self.negative(0x36, 0x73)  # 块序号错误
            self.blocks.append(uds[2:])
            self.expected_bsc = (self.expected_bsc % 0x0F) + 1  # 1..15 循环,跳过 0
            return self.positive(0x36, bytes([bsc]))
        if sid == 0x37:
            if not self.download_active:
                return self.negative(0x37, 0x24)
            self.download_active = False
            return self.positive(0x37)
        if sid == 0x11:
            sub = uds[1]
            self.reset()
            return self.positive(0x11, bytes([sub]))
        if sid == 0x22:
            did = uds[1:3]
            return self.positive(0x22, did + bytes([0x00, 0x64]))
        return self.negative(sid, 0x11)  # 服务不支持


def wrap_sf(uds):
    """ISO-TP 单帧: 首字节低 4 位 = 长度,后面填 0 补满 8 字节。"""
    if len(uds) > 7:
        raise ValueError("本演示只支持单帧(<=7 字节)UDS 报文")
    return bytes([len(uds) & 0x0F]) + bytes(uds) + bytes(7 - len(uds))


def unwrap_sf(data):
    length = data[0] & 0x0F
    return bytes(data[1:1 + length])


def hexs(data):
    return " ".join("{:02X}".format(b) for b in data)


def describe_response(resp):
    if resp[0] == 0x7F:
        nrc = resp[2]
        return "负响应: {} 的 NRC 0x{:02X} ({})".format(
            SID_NAMES.get(resp[1], "服务 0x{:02X}".format(resp[1])), nrc,
            NRC_NAMES.get(nrc, "未知"))
    return "正响应 0x{:02X} ({})".format(resp[0], SID_NAMES.get(resp[0] - 0x40, ""))


def xchg(tester, ecu_bus, ecu, uds, req_note, resp_note=""):
    """完整走一遍总线: 发请求 -> ECU 处理 -> 回响应 -> 诊断仪接收。"""
    print(">>> {}  {}".format(hexs(uds), req_note))
    tester.send(can.Message(arbitration_id=REQ_ID, is_extended_id=False, data=wrap_sf(uds)))
    rx = ecu_bus.recv(timeout=1.0)
    resp = ecu.handle(unwrap_sf(rx.data))
    if resp is None:
        print("<<< (无响应)")
        print()
        return None
    ecu_bus.send(can.Message(arbitration_id=RESP_ID, is_extended_id=False, data=wrap_sf(resp)))
    tx = tester.recv(timeout=1.0)
    out = unwrap_sf(tx.data)
    tag = "<<<" if out[0] != 0x7F else "!!<"
    print("{} {}  {}".format(tag, hexs(out), resp_note or describe_response(out)))
    print()
    return out


def make_buses():
    ecu_bus = can.Bus(interface="virtual", channel="bms-uds")
    tester = can.Bus(interface="virtual", channel="bms-uds")
    return tester, ecu_bus


def full_flash_flow():
    print("=" * 64)
    print("完整刷写序列: 对应你以前测的 OTA 网络升级")
    print("=" * 64)
    ecu = DemoEcu()
    tester, ecu_bus = make_buses()

    xchg(tester, ecu_bus, ecu, bytes([0x10, 0x02]),
         "0x10 诊断会话控制: 进入编程会话(对应 OTA 的升级模式切换)")
    seed_resp = xchg(tester, ecu_bus, ecu, bytes([0x27, 0x05]),
                     "0x27 安全访问: 请求种子(对应 OTA 的升级鉴权)")
    key = bytes(b ^ 0xA5 for b in seed_resp[2:6])
    xchg(tester, ecu_bus, ecu, bytes([0x27, 0x06]) + key,
         "0x27 安全访问: 发送密钥(算法 = 种子逐字节异或 0xA5,示例)")
    xchg(tester, ecu_bus, ecu, bytes([0x2E, 0xF1, 0x84, 0x00, 0x01]),
         "0x2E 写 DID F184: 编程指纹/日期(真实刷写常见动作)")
    xchg(tester, ecu_bus, ecu, bytes([0x31, 0x01, 0xFF, 0x00]),
         "0x31 例程控制: 启动擦除例程 FF00(对应 OTA 擦除旧固件)")
    xchg(tester, ecu_bus, ecu, bytes([0x34, 0x00, 0x00, 0x11, 0x20, 0x40]),
         "0x34 请求下载: 地址 0x20,大小 0x40(对应 OTA 请求开始下载)")
    firmware = [bytes([0xAA, 0x55]), bytes([0x12, 0x34]), bytes([0xDE, 0xAD])]
    for i, chunk in enumerate(firmware):
        xchg(tester, ecu_bus, ecu, bytes([0x36, 0x01 + i]) + chunk,
             "0x36 传输数据: 块序号 {:02X}(对应 OTA 分包传输,每包带序号)".format(0x01 + i))
    xchg(tester, ecu_bus, ecu, bytes([0x37]),
         "0x37 请求退出传输(对应 OTA 传完,进入校验)")
    xchg(tester, ecu_bus, ecu, bytes([0x31, 0x01, 0xFF, 0x01]),
         "0x31 例程控制: 校验和/兼容性检查(对应 OTA 的 CRC/签名校验)")
    blocks_before_reset = list(ecu.blocks)
    xchg(tester, ecu_bus, ecu, bytes([0x11, 0x01]),
         "0x11 ECU 硬复位: 激活新固件(对应 OTA 重启生效)")

    print("收块总数: {}  ->  {}".format(len(blocks_before_reset),
          " ".join(hexs(b) for b in blocks_before_reset)))
    print("ECU 已复位,会话回到默认——和刷写完成后的真实行为一致。")
    print()
    tester.shutdown()
    ecu_bus.shutdown()


def negative_flow():
    print("=" * 64)
    print("负响应(NRC)场景: 测试用例设计的金矿")
    print("=" * 64)

    print("场景 1: 未解锁就写 DID -> 期望 NRC 0x33 securityAccessDenied")
    ecu = DemoEcu()
    tester, ecu_bus = make_buses()
    xchg(tester, ecu_bus, ecu, bytes([0x2E, 0xF1, 0x84, 0x00, 0x01]),
         "直接写 DID,不做安全访问")
    print("  对照你测过的 485: 就像给 Modbus 从站写一个『有写保护』的寄存器。")
    print()
    tester.shutdown()
    ecu_bus.shutdown()

    print("场景 2: 不做 0x34 直接发 0x36 -> 期望 NRC 0x24 requestSequenceError")
    ecu = DemoEcu()
    tester, ecu_bus = make_buses()
    xchg(tester, ecu_bus, ecu, bytes([0x36, 0x01, 0xAA, 0x55]),
         "跳过请求下载,直接传数据")
    print("  对照你测过的 OTA: 不发起升级流程,直接给板子灌固件包,必须被拒绝。")
    print()
    tester.shutdown()
    ecu_bus.shutdown()

    print("场景 3: 块序号错误 -> 期望 NRC 0x73 wrongBlockSequenceCounter")
    ecu = DemoEcu()
    tester, ecu_bus = make_buses()
    xchg(tester, ecu_bus, ecu, bytes([0x10, 0x02]), "先走正规流程: 进编程会话")
    seed_resp = xchg(tester, ecu_bus, ecu, bytes([0x27, 0x05]), "请求种子")
    key = bytes(b ^ 0xA5 for b in seed_resp[2:6])
    xchg(tester, ecu_bus, ecu, bytes([0x27, 0x06]) + key, "发送正确密钥")
    xchg(tester, ecu_bus, ecu, bytes([0x34, 0x00, 0x00, 0x11, 0x20, 0x40]), "请求下载")
    xchg(tester, ecu_bus, ecu, bytes([0x36, 0x05, 0xAA, 0x55]),
         "期望块序号是 01,故意发 05")
    print("  对照你测过的 OTA: 固件包序号跳变/重复,升级流程必须报错并拒绝,")
    print("  断点续传能不能对齐序号,就是靠这个场景验证的。")
    print()
    tester.shutdown()
    ecu_bus.shutdown()

    print("场景 4: 连续错密钥 -> 0x35 invalidKey,超限后 0x36 exceededNumberOfAttempts")
    ecu = DemoEcu()
    tester, ecu_bus = make_buses()
    xchg(tester, ecu_bus, ecu, bytes([0x10, 0x02]), "进编程会话")
    xchg(tester, ecu_bus, ecu, bytes([0x27, 0x05]), "请求种子")
    bad_key = bytes([0x00, 0x00, 0x00, 0x00])
    for attempt in range(1, 5):
        xchg(tester, ecu_bus, ecu, bytes([0x27, 0x06]) + bad_key,
             "第 {} 次发送错误密钥".format(attempt))
    print("  第 3 次失败后触发超限;第 4 次直接回 0x36,并且真实 ECU 还会有 0x37 延时惩罚。")
    print("  对照你测过的 OTA: 升级鉴权连续输错,锁定一段时间——暴力破解防线。")
    print()
    tester.shutdown()
    ecu_bus.shutdown()


def main():
    full_flash_flow()
    negative_flow()
    print("=" * 64)
    print("下一步: 改代码玩坏它——把某个服务的字节改错,看 ECU 怎么拒绝你。")
    print("面试官问『你怎么设计 UDS 测试用例』,你举的例子就藏在这些场景里。")


if __name__ == "__main__":
    main()
