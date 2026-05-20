# 系统架构概览

## 整体架构
Wiki-Guardian 采用多 Agent 协作架构，三个 Agent 通过知识库共享数据。

## Agent A: 采集与清洗
- 定时扫描文档源（本地文件目录）
- 使用 128K 长上下文处理完整文档
- 提取并生成结构化 Q&A 对
- 支持多种文档格式（Markdown、TXT、RST）

## Agent B: 冲突检测
- 新文档入库时检索知识库关联条目
- 使用 Chain-of-Thought 进行多步语义比对
- 检测冲突后生成变更差异报告
- 冲突级别: info / warning / critical

## Agent C: 验证与闭环
- 每日随机抽样进行红队测试
- 对抗性提问验证回答准确性
- 准确率低于 90% 触发回溯重新采集
- 生成日质量报表

## 数据流
Documents -> Agent A -> Q&A Pairs -> Agent B -> Conflict Reports -> Agent C -> Accuracy Metrics

## 存储
- SQLite 存储 Q&A 对、冲突报告、验证记录和流水线报告
- JSON 文件存储变更差异报告
