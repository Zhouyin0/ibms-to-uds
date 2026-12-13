# iBMS → 汽车 ECU 测试:学习与作品仓库

从二轮车/换电柜 BMS(iBMS)通信测试,迁移到汽车 ECU 测试(BMS 方向优先)的学习仓库。
既是我自己的知识体系,也是求职时的作品展示。

> **可见性策略**:仓库保持 **Private**——先自己吃透内容、跑熟实验、把笔记打磨到不心虚;
> 求职投递启动前(约 2 月底)在 GitHub 设置页一键转 Public,届时再把仓库链接放上简历。
> 私密期间简历不放 GitHub 链接;需要展示时,面试现场打开本地仓库演示即可。

| 目录 | 内容 | 公开策略 |
|---|---|---|
| docs/ | CAN / UDS / ISO-TP / Modbus↔UDS / OTA↔UDS 知识笔记 | 随仓库转 Public 时一起公开 |
| labs/ | 可运行协议实验脚本,python-can 虚拟总线,无需真实硬件 | 同上,作品核心 |
| career/ | 8 周路线图、面试话术 | 同上 |
| career/resume-*.md、career/testcase-mapping.md | 简历、用例映射(含个人信息与公司细节) | 永不公开,.gitignore 已排除 |

## 快速开始

```
pip install -r requirements.txt      # 只有 CAN/UDS 两个实验需要
python labs/modbus_rtu_tool.py demo # 零依赖,先跑这个
python labs/can_virtual_demo.py
python labs/uds_flash_demo.py
```

三个脚本分别对应我的三段经历:

1. **modbus_rtu_tool.py** —— 我每天测的 485/Modbus 报文,逐字节拆开看。
2. **can_virtual_demo.py** —— 从 485 的世界跳进 CAN 的世界,理解帧字段。
3. **uds_flash_demo.py** —— 在虚拟总线上完整复现 UDS 刷写序列,并专门构造负响应(NRC)场景。
   这条序列和我以前测的 OTA 网络升级是同构的:鉴权→擦除→分包传输→校验→重启。

## 面试时怎么介绍这个仓库

> "我之前做二轮车 BMS 的通信协议测试,485/Modbus、MQTT/TCP、OTA 网络升级都测过。
> 为了向汽车 ECU 测试迁移,我系统学了 CAN 和 UDS,并用 python-can 在虚拟总线上
> 复现了 UDS 刷写序列(0x10→0x27→0x31→0x34→0x36→0x37→0x11),还专门写了
> 负响应场景的实验——因为测试的本能就是:不光测正流程,还要测每一条错误路径。"

## 两条主线

- **学习主线**:career/roadmap-8weeks.md,从 CAN 到 UDS 到电池 Pack,8 周闭环。
- **求职主线**:简历与面试话术在 career/ 下(私有),面试必答题的答案全部写成了口语稿。

## 声明

仓库内容为个人学习笔记,示例中的 CAN ID、DID、例程 ID 均为教学用简化取值,
真实车型由各 OEM 诊断规范(DBC/ODX)定义。
