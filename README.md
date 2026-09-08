# upgraded-docs

FANUC 工业机器人知识库检索框架 — SQLite + BM25 + 向量混合检索 + MCP Server

## 架构

```
backend/
  search_engine.py   # BM25 + 向量 RRF 混合检索 + reranker + 反馈学习
  llm_generator.py   # LLM 生成层（OpenAI-compatible）
  server.py          # Flask REST API
scripts/
  mcp_server.py      # MCP Server（Claude Code / Cursor 集成）
tests/
  test_recall.py     # Golden set 召回率测试
requirements.txt
```

## 功能

- **BM25 + 向量混合检索**：jieba 分词 + fastembed 嵌入 + RRF 融合
- **Cross-Encoder Reranker**：BAAI/bge-reranker-base 二次排序
- **查询反馈学习**：记录用户点击，提升后续排名
- **LLM 生成**：基于检索结果生成自然语言回答
- **MCP Server**：5 个工具（search / get_document / list_categories / get_stats / record_feedback / ask）

## Benchmark

| 指标 | 值 |
|------|-----|
| 测试集 | 73 条（56 有答案 + 17 无答案） |
| Recall@5 | 95% (53/56) |
| MRR | 0.773 |
| 无答案准确率 | 100% (17/17) |

## 快速开始

```bash
pip install -r requirements.txt
# 导入知识库（需要自己的文档）
python3 scripts/import_docs.py --source <your-docs-dir>
# 启动 MCP Server
python3 scripts/mcp_server.py
```

## MCP 集成

```json
{
  "mcpServers": {
    "upgraded-docs": {
      "command": "python3",
      "args": ["<your-path>/scripts/mcp_server.py"]
    }
  }
}
```

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| RERANK_ENABLED | 启用 reranker | 1（启用） |
| LM_STUDIO_URL | LM Studio 地址 | http://localhost:1234/v1 |
| OPENAI_API_KEY | OpenAI API Key | - |
| LLM_BASE_URL | LLM API 地址 | https://api.openai.com/v1 |
| LLM_MODEL | LLM 模型名 | gpt-4o-mini |

## License

MIT
# Sample 1
# Sample 2
# Sample 3
# Sample 4
# Sample 5
# Sample 6
# Sample 7
# Sample 8
# Sample 9
# Sample 10
# Sample 11
# Sample 12
# Sample 13
# Sample 14
# Sample 15
# Sample 16
# Sample 17
# Sample 18
# Sample 19
# Sample 20
# Sample 21
# Sample 22
# Sample 23
# Sample 24
# Sample 25
# Sample 26
# Sample 27
# Sample 28
# Sample 29
# Sample 30
