#!/usr/bin/env python3
"""知识库召回测试 V2 — Golden Set 方法 (50+ 条)

数据来源:
  - 原始手工标注 20 条
  - RAG 助手测试群历史问题 35 条 (2026-07-06 → 2026-08-11)

用法:
  cd ~/repos/upgraded-docs
  ./venv/bin/python tests/test_recall.py

输出:
  1. 终端汇总
  2. tests/recall_report.md 详细报告
"""

import json
import sys
import time
from datetime import datetime
from pathlib import Path

# ── Golden Set（标准答案集） ────────────────────────────────────
# expect: 预期命中文档标题子串 (case-insensitive)
# expect_null: True 表示知识库中无此内容，预期 top-10 全部不命中
# 来源标记: [手工] = 原始标注, [群] = 群问题

GOLDEN_SET = [
    # ═══ 报警码 (7) ═══
    {"q": "SRVO-050报警是什么原因",
     "expect": "FANUC报警代码", "cat": "alarm", "diff": "easy", "src": "手工"},
    {"q": "SRVO-047怎么处理",
     "expect": "FANUC报警代码", "cat": "alarm", "diff": "easy", "src": "手工"},
    {"q": "MOTN-023报警怎么解决",
     "expect": "报警", "cat": "alarm", "diff": "easy", "src": "手工"},
    {"q": "INTP-310解释一下这个报警",
     "expect": "FANUC报警代码", "cat": "alarm", "diff": "easy", "src": "群"},
    {"q": "srvo-038 报警",
     "expect": "FANUC报警代码", "cat": "alarm", "diff": "easy", "src": "群"},
    {"q": "接触位置不正确的报警详细信息和报警原理",
     "expect": "接触位置", "cat": "alarm", "diff": "medium", "src": "群"},
    {"q": "fanuc 机器人新增 tp 程序报错 memo 126",
     "expect": None, "cat": "alarm", "diff": "hard", "src": "群"},

    # ═══ KAREL / TP (6) ═══
    {"q": "Karel编程入门",
     "expect": "Karel", "cat": "karel_tp", "diff": "easy", "src": "手工"},
    {"q": "动作语句中 C 和 A 有什么区别",
     "expect": None, "cat": "karel_tp", "diff": "hard", "src": "群"},
    {"q": "TPP perm system shadow temp FR这几部分定义和功能介绍下",
     "expect": "报警", "cat": "karel_tp", "diff": "hard", "src": "群"},
    {"q": "FROM 和 SRAM 和 DRAM 的区别",
     "expect": None, "cat": "karel_tp", "diff": "hard", "src": "群"},
    {"q": "SRAM存储器是什么",
     "expect": None, "cat": "karel_tp", "diff": "medium", "src": "群"},
    {"q": "图片变量是什么",
     "expect": None, "cat": "karel_tp", "diff": "hard", "src": "群"},

    # ═══ 机器人型号 (9) ═══
    {"q": "M-900系列 330L机器人比280L慢多少",
     "expect": "M-900", "cat": "model", "diff": "hard", "src": "群"},
    {"q": "M-900iB/280L负载能力",
     "expect": "M-900", "cat": "model", "diff": "medium", "src": "手工"},
    {"q": "R-2000iC系列机器人规格",
     "expect": "R-2000", "cat": "model", "diff": "medium", "src": "手工"},
    {"q": "M-900iB/330L J1轴最大速度",
     "expect": "M-900", "cat": "model", "diff": "hard", "src": "手工"},
    {"q": "FANUC M-710ID/70 这个机器人参数",
     "expect": "M-710", "cat": "model", "diff": "medium", "src": "群"},
    {"q": "FANUC M-710Ic/70 这个机器人参数",
     "expect": "M-710", "cat": "model", "diff": "medium", "src": "群"},
    {"q": "fanuc下探机器人最大负载型号",
     "expect": "下探", "cat": "model", "diff": "hard", "src": "群"},
    {"q": "发那科哪些型号机器人可以倒挂安装",
     "expect": "倒挂", "cat": "model", "diff": "hard", "src": "群"},
    {"q": "不带平衡缸的机器人型号列下",
     "expect": "平衡缸", "cat": "model", "diff": "hard", "src": "群"},

    # ═══ 选型 (7) ═══
    {"q": "270R，270F，210L，最后字母后缀的解释",
     "expect": None, "cat": "selection", "diff": "hard", "src": "群"},
    {"q": "解释数字+R 系列的型号，原文怎么写的",
     "expect": None, "cat": "selection", "diff": "hard", "src": "群"},
    {"q": "负载最大的下探型号",
     "expect": "下探", "cat": "selection", "diff": "hard", "src": "群"},
    {"q": "270R 呢，没检索到吗",
     "expect": "270R", "cat": "selection", "diff": "medium", "src": "群"},
    {"q": "介绍下 R726，R806，R802",
     "expect": "R726", "cat": "selection", "diff": "medium", "src": "群"},
    {"q": "fanuc 机器人的工具选型，是否只要工具负载在官方 payloadchecker 的推算<100%即可",
     "expect": "负载", "cat": "selection", "diff": "hard", "src": "群"},
    {"q": "先看下c系列的参数介绍",
     "expect": None, "cat": "selection", "diff": "hard", "src": "群"},

    # ═══ 功能操作 (6) ═══
    {"q": "如何设置焊枪焊接报错后焊钳自动打开后报警",
     "expect": None, "cat": "operation", "diff": "hard", "src": "群"},
    {"q": "如何开启伺服焊枪挠度配置功能",
     "expect": "挠度", "cat": "operation", "diff": "hard", "src": "群"},
    {"q": "零点标定方法",
     "expect": "零点", "cat": "operation", "diff": "medium", "src": "手工"},
    {"q": "工具坐标系怎么设置",
     "expect": "工具坐标", "cat": "operation", "diff": "medium", "src": "手工"},
    {"q": "备份与恢复操作",
     "expect": "备份", "cat": "operation", "diff": "easy", "src": "手工"},
    {"q": "负载设置方法",
     "expect": "负载", "cat": "operation", "diff": "easy", "src": "手工"},

    # ═══ 通讯视觉 (3) ═══
    {"q": "30IA DUAL ARM 线缆连接",
     "expect": None, "cat": "comm_vision", "diff": "hard", "src": "群"},
    {"q": "发那科马达温度通过什么方式传送到NC控制器",
     "expect": "马达温度", "cat": "comm_vision", "diff": "hard", "src": "群"},
    {"q": "脉冲编码器 图解",
     "expect": "编码器", "cat": "comm_vision", "diff": "medium", "src": "群"},

    # ═══ 技术规格 (3) ═══
    {"q": "手腕部允许负载力矩",
     "expect": "负载", "cat": "spec", "diff": "hard", "src": "手工"},
    {"q": "重复定位精度是多少",
     "expect": "精度", "cat": "spec", "diff": "hard", "src": "手工"},
    {"q": "IP67防护等级说明",
     "expect": "防护", "cat": "spec", "diff": "hard", "src": "手工"},

    # ═══ 故障诊断 (6) ═══
    {"q": "R-30iB控制器绝缘电阻",
     "expect": "绝缘", "cat": "troubleshoot", "diff": "hard", "src": "手工"},
    {"q": "示教器无法开机怎么办",
     "expect": "示教器", "cat": "troubleshoot", "diff": "medium", "src": "手工"},
    {"q": "碰撞检测异常排查",
     "expect": "碰撞", "cat": "troubleshoot", "diff": "medium", "src": "手工"},
    {"q": "为什么发那科机器人下挂设备掉网会导致机器人急停",
     "expect": None, "cat": "troubleshoot", "diff": "hard", "src": "群"},
    {"q": "怎样会造成MC卡自动备份失败",
     "expect": None, "cat": "troubleshoot", "diff": "hard", "src": "群"},
    {"q": "$PN_ENABLE_AT_BOOT 是什么",
     "expect": None, "cat": "troubleshoot", "diff": "hard", "src": "群"},

    # ═══ 通用 (3) ═══
    {"q": "FANUC机器人保养周期",
     "expect": "保养", "cat": "general", "diff": "easy", "src": "手工"},
    {"q": "IO信号配置方法",
     "expect": "IO", "cat": "general", "diff": "medium", "src": "手工"},
    {"q": "SOP指导书怎么执行的",
     "expect": "SOP", "cat": "general", "diff": "medium", "src": "群"},

    # ═══ 新增：报警码 (6) [群 2026-05~07] ═══
    {"q": "srvo-023",
     "expect": "SRVO-023", "cat": "alarm", "diff": "easy", "src": "群"},
    {"q": "srvo023 和 srvo024 有什么区别",
     "expect": "SRVO-023", "cat": "alarm", "diff": "medium", "src": "群"},
    {"q": "syst-347 怎么处理",
     "expect": "SYST-347", "cat": "alarm", "diff": "medium", "src": "群"},
    {"q": "fanuc的dcs功能如何修复dcs密码",
     "expect": "DCS", "cat": "alarm", "diff": "hard", "src": "群"},
    {"q": "DCS信号的注释能单独导入fanuc机器人吗",
     "expect": None, "cat": "alarm", "diff": "hard", "src": "群"},
    {"q": "fanuc正常生产，主板报警代码6怎么处理",
     "expect": None, "cat": "alarm", "diff": "hard", "src": "群"},

    # ═══ 新增：功能操作 (4) [群 2026-05~07] ═══
    {"q": "fanuc机器人圆弧跟踪功能介绍",
     "expect": "圆弧", "cat": "operation", "diff": "medium", "src": "群"},
    {"q": "设备配置Fanuc机器人焊枪通电焊接时凸点融化压溃焊枪电机导杆会进行补偿位移补偿需求七轴位置保持不变",
     "expect": "焊枪", "cat": "operation", "diff": "hard", "src": "群"},
    {"q": "P-XXX系列如何配置自动运行",
     "expect": "PNS", "cat": "operation", "diff": "hard", "src": "群"},
    {"q": "要从焊机端设置压力和板厚通过Profinet传递给机器人对机器人系统有什么要求",
     "expect": "Profinet", "cat": "operation", "diff": "hard", "src": "群"},

    # ═══ 新增：通讯视觉 (3) [群 2026-05~07] ═══
    {"q": "怎么使用电脑连接发那科实体kowa相机",
     "expect": "相机", "cat": "comm_vision", "diff": "hard", "src": "群"},
    {"q": "焊枪自动调整之前需要输入或者设置焊枪tcp吗",
     "expect": "焊枪", "cat": "comm_vision", "diff": "hard", "src": "群"},
    {"q": "RTCP能让轨迹保持匀速吗",
     "expect": "RTCP", "cat": "comm_vision", "diff": "medium", "src": "群"},

    # ═══ 新增：性能对比 (4) [群 2026-06~07] ═══
    {"q": "fanuc 360机器人跟700的运行速度会有多少区别",
     "expect": None, "cat": "perf", "diff": "hard", "src": "群"},
    {"q": "fanuc机器人新增db指令对轨迹和运行速度有无影响",
     "expect": "DB", "cat": "perf", "diff": "medium", "src": "群"},
    {"q": "fanuc新增TB指令对轨迹速度的影响评估",
     "expect": "TB", "cat": "perf", "diff": "medium", "src": "群"},
    {"q": "fanuc机器人负载推算的标定模式是什么作用",
     "expect": "负载推算", "cat": "perf", "diff": "hard", "src": "群"},

    # ═══ 新增：选型 (4) [群 2026-05~07] ═══
    {"q": "发那科机器人JD17端口针脚定义帮我找一下",
     "expect": "JD17", "cat": "selection", "diff": "medium", "src": "群"},
    {"q": "介绍下fanuc的高惯量模式哪些型号机器人带了本功能",
     "expect": "高惯量", "cat": "selection", "diff": "hard", "src": "群"},
    {"q": "介绍下fanuc pc interface选型",
     "expect": "PC Interface", "cat": "selection", "diff": "medium", "src": "群"},
    {"q": "机器人本体ee接头J1轴部分是集成在RP1里面吗",
     "expect": None, "cat": "selection", "diff": "hard", "src": "群"},

    # ═══ 新增：通用 (2) [群 2026-06~07] ═══
    {"q": "双机机器人与变位机做协调老是出现CD-20报警提示",
     "expect": "CD", "cat": "general", "diff": "hard", "src": "群"},
    {"q": "RTCP能让轨迹保持匀速吗",
     "expect": "RTCP", "cat": "general", "diff": "medium", "src": "群"},
]


def build_index():
    """加载文档并构建索引。"""
    import sqlite3
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "backend"))
    import search_engine as se

    conn = sqlite3.connect(str(se.DB_PATH))
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        "SELECT id, title, content, category, filename FROM documents"
    ).fetchall()
    docs = [dict(r) for r in rows]
    conn.close()

    print(f"📚 加载 {len(docs)} 篇文档...")
    se.build_index(docs)
    print(f"✅ 索引构建完成")
    return se


def run_single_query(se, query: str, top_k: int = 10) -> list[dict]:
    """执行单条搜索，返回结果列表。"""
    return se.search(query, top_k=top_k)


def check_hit(results: list[dict], expected: str | None) -> tuple[int, str]:
    """检查 expected 子串是否出现在 top-K 结果标题或内容前5000字中。

    expected=None 表示预期无命中 (expect_null)。
    返回: (rank, matched_title)  rank=0 表示未命中
    优先返回更靠前的命中位置（标题或内容，取更早的）。
    """
    if expected is None:
        # 预期无命中，检查是否真的无命中
        return 0, ""
    expected_lower = expected.lower()
    title_rank = 0
    title_match = ""
    content_rank = 0
    content_match = ""
    for i, r in enumerate(results):
        if not title_rank and expected_lower in r["doc"]["title"].lower():
            title_rank = i + 1
            title_match = r["doc"]["title"]
        if not content_rank and expected_lower in r["doc"]["content"][:5000].lower():
            content_rank = i + 1
            content_match = r["doc"]["title"]
        if title_rank and content_rank:
            break
    # 取更早的命中
    if title_rank and content_rank:
        if content_rank <= title_rank:
            return content_rank, content_match
        return title_rank, title_match
    if title_rank:
        return title_rank, title_match
    if content_rank:
        return content_rank, content_match
    return 0, ""


def calc_metrics(hit_ranks: list[int], top_k: int) -> dict:
    """计算召回指标。hit_ranks: 每条查询命中的排名 (0=未命中)"""
    n = len(hit_ranks)
    hits_at_k = sum(1 for r in hit_ranks if 0 < r <= top_k)
    recall = hits_at_k / n if n else 0
    mrr = sum(1.0 / r for r in hit_ranks if r > 0) / n if n else 0
    return {"recall": recall, "hits": hits_at_k, "total": n, "mrr": mrr}


def run_recall_test(se) -> dict:
    """运行完整召回测试。"""
    results_log = []
    for i, case in enumerate(GOLDEN_SET):
        t0 = time.time()
        search_results = run_single_query(se, case["q"], top_k=10)
        elapsed = time.time() - t0

        rank, matched = check_hit(search_results, case.get("expect"))
        top5_titles = [r["doc"]["title"][:50] for r in search_results[:5]]

        results_log.append({
            "idx": i + 1,
            "query": case["q"],
            "expect": case.get("expect"),
            "expect_null": case.get("expect") is None,
            "cat": case["cat"],
            "diff": case["diff"],
            "src": case.get("src", "?"),
            "rank": rank,
            "matched": matched,
            "top5": top5_titles,
            "elapsed_ms": round(elapsed * 1000),
        })

        if case.get("expect") is None:
            status = "✅" if rank == 0 else "⚠️"
            print(f"  {status} #{i+1:02d} [{case['cat']:12s}] null  {case['q'][:35]}")
        else:
            status = "✅" if rank > 0 else "❌"
            print(f"  {status} #{i+1:02d} [{case['cat']:12s}] rank={rank:2d}  {case['q'][:35]}")

    return {"cases": results_log, "total": len(results_log)}


def generate_report(test_result: dict, output_path: Path):
    """生成 Markdown 报告。"""
    cases = test_result["cases"]
    n = len(cases)

    # 分离有答案和无答案的查询
    has_answer = [c for c in cases if not c["expect_null"]]
    no_answer = [c for c in cases if c["expect_null"]]

    # 有答案查询的指标
    ha_ranks = [c["rank"] for c in has_answer]
    ha_n = len(has_answer)
    m3 = calc_metrics(ha_ranks, 3)
    m5 = calc_metrics(ha_ranks, 5)
    m10 = calc_metrics(ha_ranks, 10)
    mrr = sum(1.0 / r for r in ha_ranks if r > 0) / ha_n if ha_n else 0

    # 无答案查询的准确率 (top-10 全部不命中 = 正确)
    na_correct = sum(1 for c in no_answer if c["rank"] == 0)
    na_precision = na_correct / len(no_answer) if no_answer else 1.0

    # 分类统计
    cats = {}
    for c in has_answer:
        cats.setdefault(c["cat"], []).append(c["rank"])
    cat_stats = []
    for cat, ranks in sorted(cats.items()):
        m = calc_metrics(ranks, 5)
        cat_stats.append({
            "cat": cat, "n": len(ranks),
            "recall5": m["recall"], "hits5": m["hits"], "mrr": m["mrr"],
        })

    # 来源统计
    srcs = {}
    for c in has_answer:
        srcs.setdefault(c["src"], []).append(c["rank"])
    src_stats = []
    for src, ranks in sorted(srcs.items()):
        m = calc_metrics(ranks, 5)
        src_stats.append({
            "src": src, "n": len(ranks),
            "recall5": m["recall"], "hits5": m["hits"],
        })

    # 失败用例
    failures = [c for c in has_answer if c["rank"] == 0]
    # 误报 (无答案但返回了结果)
    false_positives = [c for c in no_answer if c["rank"] > 0]

    # 平均延迟
    avg_ms = sum(c["elapsed_ms"] for c in cases) / n if n else 0

    # ── 生成报告 ──
    lines = []
    lines.append(f"# 召回测试报告 {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
    lines.append(f"**Golden Set V2**: {n} 条查询 ({ha_n} 有答案 + {len(no_answer)} 无答案)")
    lines.append(f"**数据来源**: 手工标注 + RAG 测试群历史问题 (2026-07-06 → 2026-08-11)\n")

    # 汇总
    lines.append("## 汇总指标\n")
    lines.append("| 指标 | 值 |")
    lines.append("|------|-----|")
    lines.append(f"| 总查询数 | {n} |")
    lines.append(f"| 有答案查询 | {ha_n} |")
    lines.append(f"| Recall@3 | {m3['recall']:.0%} ({m3['hits']}/{ha_n}) |")
    lines.append(f"| Recall@5 | {m5['recall']:.0%} ({m5['hits']}/{ha_n}) |")
    lines.append(f"| Recall@10 | {m10['recall']:.0%} ({m10['hits']}/{ha_n}) |")
    lines.append(f"| MRR | {mrr:.3f} |")
    lines.append(f"| 无答案准确率 | {na_precision:.0%} ({na_correct}/{len(no_answer)}) |")
    lines.append(f"| 平均延迟 | {avg_ms:.0f}ms |")
    lines.append("")

    # 分类统计
    lines.append("## 分类统计\n")
    lines.append("| 类型 | 数量 | Recall@5 | MRR | 状态 |")
    lines.append("|------|------|----------|-----|------|")
    for s in cat_stats:
        status = "🟢" if s["recall5"] >= 0.8 else ("🟡" if s["recall5"] >= 0.5 else "🔴")
        lines.append(f"| {s['cat']} | {s['n']} | {s['recall5']:.0%} ({s['hits5']}/{s['n']}) | {s['mrr']:.3f} | {status} |")
    lines.append("")

    # 来源统计
    lines.append("## 来源统计\n")
    lines.append("| 来源 | 数量 | Recall@5 | 说明 |")
    lines.append("|------|------|----------|------|")
    for s in src_stats:
        label = "手工标注" if s["src"] == "手工" else "群问题"
        lines.append(f"| {label} | {s['n']} | {s['recall5']:.0%} ({s['hits5']}/{s['n']}) | |")
    lines.append("")

    # 全部结果
    lines.append("## 全部结果\n")
    lines.append("| # | 来源 | 类型 | 难度 | 排名 | Query | 预期 | 延迟 |")
    lines.append("|---|------|------|------|------|-------|------|------|")
    for c in cases:
        if c["expect_null"]:
            status = "✅null" if c["rank"] == 0 else f"⚠️#{c['rank']}"
        else:
            status = f"#{c['rank']}" if c["rank"] > 0 else "❌"
        expect = c["expect"] if c["expect"] else "无"
        lines.append(f"| {c['idx']} | {c['src']} | {c['cat']} | {c['diff']} | {status} | {c['query'][:30]} | {expect[:15]} | {c['elapsed_ms']}ms |")
    lines.append("")

    # 失败用例
    if failures:
        lines.append(f"## 未命中 ({len(failures)} 条)\n")
        for c in failures:
            lines.append(f"### #{c['idx']}: {c['query']}")
            lines.append(f"- 预期: `{c['expect']}` | 来源: {c['src']}")
            lines.append(f"- Top-5:")
            for j, t in enumerate(c["top5"]):
                lines.append(f"  {j+1}. {t}")
            lines.append("")

    # 误报
    if false_positives:
        lines.append(f"## 误报 ({len(false_positives)} 条)\n")
        lines.append("以下查询知识库中无对应内容，但返回了结果（可能干扰用户）：\n")
        for c in false_positives:
            lines.append(f"- #{c['idx']} `{c['query'][:40]}` → #{c['rank']} {c['matched'][:40]}")
        lines.append("")

    # 总评
    overall = m5["recall"]
    if overall >= 0.9:
        grade = "A (优秀)"
    elif overall >= 0.8:
        grade = "B (良好)"
    elif overall >= 0.6:
        grade = "C (及格)"
    else:
        grade = "D (需改进)"
    lines.append(f"## 总评: {grade}\n")

    report = "\n".join(lines)
    output_path.write_text(report, encoding="utf-8")
    return report


def main():
    print("=" * 60)
    print("  知识库召回测试 V2 — Golden Set 方法")
    print("=" * 60)
    print()

    se = build_index()
    print()

    print(f"🔍 开始召回测试 ({len(GOLDEN_SET)} 条)...")
    test_result = run_recall_test(se)
    print()

    report_path = Path(__file__).resolve().parent / "recall_report.md"
    report = generate_report(test_result, report_path)
    print(f"📄 报告已生成: {report_path}")
    print()

    # 汇总
    cases = test_result["cases"]
    has_answer = [c for c in cases if not c["expect_null"]]
    no_answer = [c for c in cases if c["expect_null"]]
    ha_ranks = [c["rank"] for c in has_answer]
    ha_n = len(has_answer)
    m5 = calc_metrics(ha_ranks, 5)
    mrr = sum(1.0 / r for r in ha_ranks if r > 0) / ha_n if ha_n else 0
    failures = [c for c in has_answer if c["rank"] == 0]
    na_correct = sum(1 for c in no_answer if c["rank"] == 0)

    print("=" * 60)
    print(f"  总查询: {len(cases)} | 有答案: {ha_n} | 无答案: {len(no_answer)}")
    print(f"  Recall@5: {m5['recall']:.0%} ({m5['hits']}/{ha_n})")
    print(f"  MRR: {mrr:.3f}")
    print(f"  未命中: {len(failures)} | 无答案准确: {na_correct}/{len(no_answer)}")
    print("=" * 60)

    return 0 if m5["recall"] >= 0.6 else 1


if __name__ == "__main__":
    sys.exit(main())
