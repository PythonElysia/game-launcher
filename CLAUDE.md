# CLAUDE.md — 游戏启动器项目

> 本文件为 Claude Code 提供项目工作指引。
> 上级目录 `D:\vibecoding\CLAUDE.md` 中的通用约定同样适用。

---

## 项目简介

Windows 游戏启动器 — Steam 风格的桌面应用，管理本地游戏并快速启动。
Python + PySide6 实现。

---

## 标准文件路径

开发过程中必须参考以下文档，路径均为项目根目录下的相对路径：

| 文档 | 路径 | 用途 |
|------|------|------|
| 项目需求 | [docs/requirements/项目需求.md](docs/requirements/项目需求.md) | 完整功能需求清单 |
| 技术规范 | [docs/tech/技术规范.md](docs/tech/技术规范.md) | 技术栈、编码规范、项目结构 |
| 设计规范 | [docs/design/设计规范.md](docs/design/设计规范.md) | UI 配色、布局、交互标准 |
| 执行规范 | [docs/execution/执行规范.md](docs/execution/执行规范.md) | 开发阶段划分、工作流程 |
| 设计规格 | [docs/superpowers/specs/2026-06-14-游戏启动器-design.md](docs/superpowers/specs/2026-06-14-游戏启动器-design.md) | 完整设计规格 |
| 实现计划 | [docs/superpowers/plans/](docs/superpowers/plans/) | 详细实现步骤计划 |

---

## 工作说明

### 开始任何开发工作前
1. 阅读 `docs/execution/执行规范.md`，确认当前所在阶段
2. 阅读 `docs/design/设计规范.md`，确认 UI 标准
3. 阅读 `docs/tech/技术规范.md`，确认技术约定

### 开发节奏
- **小步快跑**：每次只做一个任务，完成并验证后再做下一个
- **稳定优先**：任何时候程序都要能正常启动运行
- **先验证再推进**：每个阶段完成后确认无误再进入下一阶段

### 编码规范（摘要）
- 文件/函数命名：小写 + 下划线（snake_case）
- 类命名：大驼峰（PascalCase）
- 注释使用中文
- 导入顺序：标准库 → 第三方库 → 项目模块
- 遵循 `docs/tech/技术规范.md` 中的完整规范

### 开发日志
- 每次工作结束写入 `devlog/YYYY-MM-DD.md`
- 模板见 `docs/execution/执行规范.md`

### 文件修改原则
- 每次只修改 1-2 个文件
- 修改前确认当前程序可运行
- 遵循 `docs/execution/执行规范.md` 中的变更控制规则

---

## 当前状态

- **当前阶段**：✅ 全部完成
- **最后更新**：2026-06-14（阶段 3 完成）
