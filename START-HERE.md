# 从这里开始（每次不知道干嘛时，先看这个文件）

## 这是什么？

一个属于你的学习仓库：**知识笔记 + 可运行的实验脚本 + 求职材料**，服务于一件事——
把你从二轮 iBMS 测试迁移到汽车 ECU 测试岗。

重要：**你不需要懂 Git 就能用它**。它就是 D:\ABMS 下面的一个普通文件夹，
用记事本、VSCode 或任何编辑器打开里面的文件就行。Git 只做两件事：

1. 记录你每天的学习痕迹（打勾、改笔记的历史都在）——自律的证据；
2. 2 月底一键放到 GitHub 给面试官看——简历作品。

## 每天怎么用（就 3 步）

1. 打开 `career\roadmap-8weeks.md`，看本周该做什么；
2. 按计划读 `docs\` 里的笔记、跑 `labs\` 里的脚本；
3. 完成一项，把对应的 `- [ ]` 改成 `- [x]`（打勾）。

跑脚本的方法：在 D:\ABMS 打开终端（地址栏输入 cmd 回车），然后输入：

    python labs\modbus_rtu_tool.py demo

## 文件地图（哪个文件什么时候用）

| 文件 | 什么时候用 |
|---|---|
| career\roadmap-8weeks.md | 每周日看一次，每周勾一次 |
| career\pitch-30s.md | 今晚开始，每天念 3 遍 |
| career\interview-answers-core.md | 第 3 周开始背，面试前全部过完 |
| docs\can-basics.md | 第 1 周 |
| docs\uds-services.md | 第 2 周 |
| docs\iso-tp.md | 第 3 周 |
| docs\modbus-uds-mapping.md | 随时，把你熟的 485 对到不熟的 UDS |
| docs\ota-uds-mapping.md | 第 4 周，你的核心面试故事 |
| labs\modbus_rtu_tool.py | 今晚就跑（零依赖） |
| labs\can_virtual_demo.py | 第 1 周 |
| labs\uds_flash_demo.py | 第 2 周（正流程+负响应都跑） |

## 本周 7 天日程（12/14 - 12/20，每天 1 小时左右）

| 天 | 做什么 | 完成 |
|---|---|---|
| 今天(周日) | ① 念 3 遍 pitch-30s.md 的 30 秒版；② 跑 `python labs\modbus_rtu_tool.py demo` | ☐ |
| 周一 | 读 docs\can-basics.md 前 3 节；跑 can_virtual_demo.py；对照输出复述"要点回顾"3 条 | ☐ |
| 周二 | 读 uds-services.md 的"一分钟建立模型"+"服务速查表"；跑 uds_flash_demo.py 只看正流程 | ☐ |
| 周三 | 重跑 uds_flash_demo.py 只看 4 个负响应场景；读 modbus-uds-mapping.md | ☐ |
| 周四 | 读 iso-tp.md；手算一遍 20 字节 VIN 拆包例子 | ☐ |
| 周五 | interview-answers-core.md 的 Q1、Q2 口语练 3 遍 | ☐ |
| 周六/周日 | 第一次对镜复盘：脱稿讲 ① CAN 帧和仲裁 ② OTA 和 UDS 刷写的关系，各 3 分钟 | ☐ |

看不懂的地方，直接在聊天里问我，比如："can-basics.md 里仲裁那段没看懂"——我拆开讲。
这是计划里的固定动作，不丢人，每周至少问 2 次。

## 什么时候弄 GitHub？

**现在不用管。** 它不影响任何学习。等 2 月底要转公开前，我带你 10 分钟弄完。
你现在唯一和 GitHub 有关的事：改密码 + 开 2FA（如果还没做，现在去做）。
