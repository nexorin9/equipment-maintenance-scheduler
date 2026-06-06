# 设备维保巡检排程引擎

## 项目简介

设备维保巡检排程引擎 — 读取设备台账 Excel，按班组技能/可用工时/巡检周期/设备位置约束自动生成最优巡检路线，输出排程表 Excel 供班长确认。

## 功能特性

- 自动导入设备台账（Excel/CSV）和班组数据
- 基于 OR-Tools CP-SAT 约束求解器生成最优巡检路线
- 考虑班组技能匹配、可用工时、区域限制等硬约束
- 高优先级设备优先安排的软约束优化
- Rich CLI 彩色可视化预览
- Excel 多 Sheet 导出（每日巡检计划、路线详情、设备汇总、待巡检设备）
- 班长确认交互流程，支持约束调整重新求解

## 技术栈

- Python3
- ortools（约束求解）
- pandas（数据处理）
- rich（CLI 可视化）
- openpyxl（Excel 导出）

## 安装方法

```bash
pip install -r requirements.txt
```

## 使用方法

### 基本用法

```bash
python bin/cli.py --equipment-file data/sample_equipment.csv --team-file data/sample_team.csv
```

### 完整参数

```bash
python bin/cli.py \
  --equipment-file data/sample_equipment.csv \
  --team-file data/sample_team.csv \
  --output schedule_output.xlsx \
  --building-layout data/building_layout.csv \
  --solve-timeout 300 \
  --preview
```

### 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--equipment-file` | 设备台账文件路径（必填） | - |
| `--team-file` | 班组数据文件路径（必填） | - |
| `--output` | 输出 Excel 文件路径 | schedule_output.xlsx |
| `--building-layout` | 医院建筑坐标映射文件 | data/building_layout.csv |
| `--solve-timeout` | 求解超时时间（秒） | 300 |
| `--preview/--no-preview` | 是否显示 Rich预览 | True |

## 输入文件格式

### 设备台账 CSV字段说明

| 字段 | 说明 | 示例 |
|------|------|------|
| equipment_id | 设备编号 | EQ001 |
| name | 设备名称 | 放射科CT机 |
| eq_type | 设备类型 | CT |
| floor | 楼层 | 1F |
| area | 区域 | 影像科 |
| inspect_cycle_days | 巡检周期（天） | 90 |
| last_inspect_date | 上次巡检日期 | 2026-03-01 |
| priority | 优先级（1-3，1最高） | 1 |
| team_zone | 负责班组区域 | A区 |

### 班组 CSV 字段说明

| 字段 | 说明 | 示例 |
|------|------|------|
| team_id | 班组编号 | TEAM001 |
| name | 班组名称 |维保一班 |
| skills | 技能列表（逗号分隔） | CT,MR,X光 |
| available_hours | 可用工时（小时） | 8.0 |
| zone | 负责区域 | A区 |

## 约束说明

### 硬约束（违约则无解）

- 每个设备必须在到期日前完成巡检
- 每个班组总工时不超过可用工时
- 班组技能必须与设备类型匹配
- 班组只负责其 zone 内的设备
- 每个设备只能被一个班组巡检

### 软约束（优化目标）

- 高优先级设备优先安排
- 总路线距离最短

## 输出文件说明

导出的 Excel 包含以下4 个 Sheet：

1. **每日巡检计划**：日期、班组、设备编号、设备名称、位置、预计开始时间、巡检时长
2. **路线详情**：按班组+日期，展示巡检顺序和路线距离
3. **设备汇总**：所有设备列表，标注是否已安排、优先级
4. **待巡检设备**：到期未安排或部分安排的设备清单

## 注意事项

- 数据格式要求：日期格式支持 YYYY-MM-DD、YYYY/MM/DD
- 巡检周期缺失默认90 天
- 求解超时说明：默认 300 秒，超时后输出部分解或告知用户约束过紧
- 设备名称为空则跳过该设备

## 常见问题

**Q: 求解器显示 INFEASIBLE 怎么办？**
A: 检查班组技能是否匹配设备类型、可用工时是否足够、区域分配是否合理。可使用 `--relax-priority` 等参数放宽约束。

**Q: 如何提高求解速度？**
A: 减少设备数量、放宽部分约束或增加求解超时时间。

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAcqvbWW92zabJdCmN3CSwpsVM6sd` |