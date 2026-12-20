"""Read one published Bridge snapshot and export injection machine audit evidence."""

# Report text and HTML templates retain paragraph lines for review and export.
# ruff: noqa: E501

import csv
import html
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import create_engine, select
from sqlalchemy.engine import URL

BRIDGE = Path(__file__).resolve().parents[5] / "yabo_plaform_bridge"
sys.path.insert(0, str(BRIDGE / "src"))

from yabo_plaform_bridge.archive_import import EMPTY, clean  # noqa: E402
from yabo_plaform_bridge.config import load_settings  # noqa: E402
from yabo_plaform_bridge.injection_classification import classify_piece_weight  # noqa: E402
from yabo_plaform_bridge.machine_report import archive_machine_numbers  # noqa: E402
from yabo_plaform_bridge.source_snapshot import ACTIVE, BATCH, ROWS  # noqa: E402
from yabo_plaform_bridge.workflow_classification import identifiers  # noqa: E402

OUT = Path(__file__).resolve().parent
REPORTS = OUT.parents[1]
TITLE = "注塑件未关联机台核对报告_2026-12-20"
TZ = ZoneInfo("Asia/Shanghai")
FIELDS = [
    "问题类型",
    "来源产品ID",
    "内部编号",
    "产品编号",
    "产品名称",
    "物料类别",
    "物料状态",
    "生产车间",
    "工艺类型",
    "产品单重原值",
    "基础资料机台原值",
    "模具编号",
    "芯子特征编号",
    "出模数",
    "最新工艺卡ID",
    "最新工艺卡机台线索",
    "备注",
]


def read_snapshot():
    settings = load_settings(BRIDGE / "config/environments.json", "local")
    db = json.loads((BRIDGE / "config/pilot.json").read_text())["database"]
    if db["host"] != "127.0.0.1" or int(db["port"]) != 5432:
        raise ValueError("报告只读取 Bridge 本机来源快照")
    engine = create_engine(
        URL.create(
            "postgresql+psycopg2",
            username=db["username"],
            password=os.environ.get("BRIDGE_DB_PASSWORD")
            or settings.secrets.get("BRIDGE_DB_PASSWORD"),
            host=db["host"],
            port=db["port"],
            database=db["database"],
        ),
        hide_parameters=True,
        connect_args={"connect_timeout": 5},
    )
    try:
        with engine.connect().execution_options(
            isolation_level="REPEATABLE READ"
        ) as connection:
            connection.exec_driver_sql("SET TRANSACTION READ ONLY")
            batch_id = connection.scalar(
                select(ACTIVE.c.batch_id).where(ACTIVE.c.id == 1)
            )
            batch = dict(
                connection.execute(select(BATCH).where(BATCH.c.id == batch_id))
                .mappings()
                .one()
            )
            if batch["state"] != "published":
                raise ValueError("当前快照不是已发布批次")
            data = defaultdict(list)
            records = connection.execute(
                select(ROWS.c.table_name, ROWS.c.payload).where(
                    ROWS.c.batch_id == batch_id,
                    ROWS.c.table_name.in_(["基础数据", "注塑机台信息", "工艺卡管理"]),
                )
            )
            for table, payload in records:
                data[table].append(json.loads(payload))
            connection.rollback()
        return batch, data
    finally:
        engine.dispose()


def build_rows(data):
    machines = defaultdict(list)
    by_id = {}
    for row in data["注塑机台信息"]:
        machines[clean(row.get("设备ID")).upper()].append(row)
        by_id[int(row["id"])] = clean(row.get("设备ID")).upper()
    cards = defaultdict(list)
    for row in data["工艺卡管理"]:
        if clean(row.get("是否最新")) in {"1", "1.0", "True"}:
            cards[clean(row.get("物料ID"))].append(row)
    candidates = [
        row
        for row in data["基础数据"]
        if row.get("物料状态") == "正常"
        and row.get("物料类别") in {"成品", "半成品"}
        and classify_piece_weight(row.get("产品单重")) == "injection"
    ]
    code_counts = Counter(clean(row.get("内部编号")).casefold() for row in candidates)
    result = []
    for row in sorted(
        candidates, key=lambda value: (clean(value.get("内部编号")), int(value["id"]))
    ):
        raw = clean(row.get("机台号"))
        tokens = identifiers(raw)
        resolved = archive_machine_numbers(raw, by_id) if tokens else set()
        issue = ""
        notes = []
        if raw in EMPTY:
            issue = "来源未填机台"
        elif not tokens:
            issue = "机台格式待核对"
        elif not resolved or any(len(machines[code]) != 1 for code in resolved):
            issue = "来源机台档案未唯一匹配"
        else:
            unavailable = [
                code
                for code in resolved
                if clean(machines[code][0].get("设备状态")) != "正常"
            ]
            if unavailable:
                issue = "关联来源非正常机台（附录）"
                notes.append("非正常机台：" + "、".join(sorted(unavailable)))
        if not issue:
            continue
        related = sorted(cards[clean(row["id"])], key=lambda value: int(value["id"]))
        hints = []
        for card in related:
            key = clean(card.get("机台号"))
            try:
                code = by_id.get(int(key), "")
            except ValueError:
                code = ""
            matches = machines.get(code, [])
            details = "、".join(
                clean(item.get("机台编号")) + "/" + clean(item.get("设备状态"))
                for item in matches
            )
            hints.append(
                f"卡{card['id']}：{code}（{details}）"
                if code
                else f"卡{card['id']}：来源机台ID {key or '空'} 未匹配"
            )
        if not related:
            notes.append("没有最新工艺卡线索")
        if code_counts[clean(row.get("内部编号")).casefold()] > 1:
            notes.append("内部编号重复，须先核对唯一性")
        values = [
            issue,
            row["id"],
            row.get("内部编号"),
            row.get("产品编号"),
            row.get("产品名称"),
            row.get("物料类别"),
            row.get("物料状态"),
            row.get("生产车间"),
            row.get("工艺类型"),
            row.get("产品单重"),
            row.get("机台号"),
            row.get("模具编号"),
            row.get("芯子特征编号"),
            row.get("出模数"),
            "、".join(str(card["id"]) for card in related),
            "；".join(hints),
            "；".join(notes),
        ]
        result.append(
            dict(
                zip(
                    FIELDS,
                    [
                        "（NULL）"
                        if value is None
                        else "\n".join(line.rstrip() for line in str(value).split("\n"))
                        for value in values
                    ],
                    strict=True,
                )
            )
        )
    return candidates, result


def export():
    batch, data = read_snapshot()
    candidates, rows = build_rows(data)
    counts = Counter(row["问题类型"] for row in rows)
    main = [row for row in rows if row["问题类型"] == "来源未填机台"]
    assert len({row["来源产品ID"] for row in rows}) == len(rows)
    assert all(clean(row["基础资料机台原值"]) in EMPTY for row in main)
    now = datetime.now(TZ).strftime("%Y-%m-%d %H:%M:%S %Z")
    finished = (
        datetime.fromisoformat(batch["finished_at"])
        .astimezone(TZ)
        .strftime("%Y-%m-%d %H:%M:%S")
    )
    with (REPORTS / f"{TITLE}.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    evidence = {
        "generated_at": now,
        "batch_id": batch["id"],
        "finished_at": batch["finished_at"],
        "total_source_products": len(data["基础数据"]),
        "injection_products": len(candidates),
        "counts": counts,
        "rows": rows,
    }
    (OUT / "evidence.json").write_text(
        json.dumps(evidence, ensure_ascii=False, indent=2) + "\n"
    )
    summary = "\n".join(f"| {kind} | {count} |" for kind, count in counts.items())
    workshops = Counter(row["生产车间"] for row in main)
    categories = Counter(row["物料类别"] for row in main)
    hints = sum(bool(row["最新工艺卡ID"]) for row in main)
    md = f"""# 注塑件未关联机台核对报告

整理时间：{now}。状态：来源缺项已检出，实际生产机台待业务核实。

## 核对结果

当前已发布来源快照中，共 {len(candidates):,} 条正常成品／半成品按单重判定为注塑件；其中 **{len(main):,} 条未填写机台**。机台原值分布：{dict(Counter(row["基础资料机台原值"] for row in main))}。

| 核对类别 | 产品记录数 |
| --- | ---: |
{summary}

主清单类别分布：{"、".join(f"{key} {value} 条" for key, value in categories.items())}。生产车间分布：{"、".join(f"{key or '空'} {value} 条" for key, value in workshops.items())}。

主清单有 {hints} 条存在最新工艺卡记录，另 {len(main) - hints} 条没有最新工艺卡记录。工艺卡机台仅是待核实线索，不等于已确认基础资料的默认机台；缺失、重复或非正常来源机台也在明细中标记。

## 来源与口径

- 只读来源：Bridge 本机数据库 `yabo_bridge` 的已发布快照，批次 `{batch["id"]}`，完成于 {finished}（北京时间）。全量基础数据 {len(data["基础数据"]):,} 条、注塑机台 {len(data["注塑机台信息"])} 条、工艺卡 {len(data["工艺卡管理"]):,} 条。
- 主范围：物料状态为“正常”、类别为“成品／半成品”，复用 Bridge 当前 `classify_piece_weight` 判为注塑件。包括多个有效单重的多原料产品；不以车间名称替代注塑分类。停用、其他工序件及单重待核对产品不计入主清单。
- 未填写机台：机台号为空或既定占位符。另列格式异常、来源机台未唯一匹配和关联非正常机台，不能将这些附录全部称为“未填”。
- 来源机台核对复用 Bridge 报表解析规则：带 M 的编号规范化；纯数字按来源机台主键解释。匹配同批来源机台“设备ID”，非 OS 系统目标档案匹配结果。
- 最新工艺卡只取“是否最新”=1；以“物料ID”关联来源产品ID，以卡内“机台号”关联来源机台主键。多张最新卡逐张保留，不擅自选一张。
- 内部编号和客户产品编号分列；按来源产品ID逐条统计，不按可能重复的编码合并。完整来源机台原值保留，未自动选择、回填或更改来源。
- 未刷新源库，未查询 OS 系统实时产品或机台关联，未发起业务同步；本报告不能据此断言 OS 系统当前缺少机台关联，也不能代表源系统实时状态。

## 处理建议

先核对最新工艺卡与实际生产记录，补齐基础资料机台。单模具、多机台产品同步时按已确认规则仅取来源顺序中的第一个机台；来源没有机台时继续待处理，不从工艺卡自动推测。首个机台未匹配时也不改用后续机台。

出件方案与机台关联分开核对：出件方案要求产出产品已确认为注塑件，但缺少机台本身不阻止建立出件方案；产品生产配置还需要已存在的机台、模具及有效出件方案。

## 完整明细与验证

- [可搜索及打印版]({TITLE}.html)：完整 {len(rows)} 条，默认展示全部，按问题类型及关键词筛选。
- [CSV 核对表]({TITLE}.csv)：相同明细，可用 Excel 打开。
- [核对证据](outputs/injection-missing-machines-20261220/evidence.json)及[生成脚本](outputs/injection-missing-machines-20261220/export_report.py)。

读取在同一可重复读、只读事务中完成并回滚。已校验来源产品ID唯一、主清单占位符、各类别汇总和导出行数，CSV 重新读取与证据逐项比较一致。无生产数据变更，无需升级模块或重启服务。

返回[问题报告目录](README.md)。
"""
    (REPORTS / f"{TITLE}.md").write_text(md)
    headers = "".join(f"<th>{html.escape(field)}</th>" for field in FIELDS)
    body = "".join(
        "<tr>"
        + "".join(
            f"<td>{html.escape(row[field]).replace(chr(10), '<br>')}</td>"
            for field in FIELDS
        )
        + "</tr>"
        for row in rows
    )
    options = "".join(f"<option>{html.escape(kind)}</option>" for kind in counts)
    page = f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>注塑件未关联机台核对报告</title>
<style>body{{font:14px/1.6 system-ui;margin:28px;color:#18302b}}h1{{font-size:25px}}.tools{{display:flex;gap:12px;align-items:center;margin:18px 0}}input,select{{padding:9px;border:1px solid #b8c8c1;border-radius:6px}}input{{width:300px}}.table{{overflow:auto;max-height:72vh}}table{{border-collapse:collapse;min-width:2600px;width:100%}}th,td{{padding:8px 12px;border:1px solid #d9e2dc;white-space:pre-wrap;min-width:90px}}th{{position:sticky;top:0;background:#e8f0ec}}tr:nth-child(even){{background:#f7f9f8}}@media print{{.tools{{display:none}}.table{{max-height:none;overflow:visible}}table{{min-width:0;font-size:8px}}th,td{{min-width:0;padding:3px}}@page{{size:A3 landscape}}}}</style>
<h1>注塑件未关联机台核对报告</h1><p>正常注塑件 {len(candidates):,} 条，未填机台 <strong>{len(main)}</strong> 条。快照完成：{finished}（北京时间）。</p>
<p>批次 {batch["id"]}；仅核对来源，不代表 OS 系统当前关联状态。工艺卡为待核实线索，不自动回填。</p>
<div class="tools"><input id="q" aria-label="搜索产品" placeholder="搜索内部编号、产品编号、名称或模具"><select id="kind" aria-label="问题类型"><option value="">全部问题类型</option>{options}</select><span id="count"></span><a href="{TITLE}.csv">下载 CSV</a></div>
<div class="table"><table><thead><tr>{headers}</tr></thead><tbody>{body}</tbody></table></div>
<script>const rows=[...document.querySelectorAll('tbody tr')],q=document.querySelector('#q'),kind=document.querySelector('#kind');function filter(){{let n=0;for(const r of rows){{r.hidden=!(r.textContent.toLowerCase().includes(q.value.trim().toLowerCase())&&(!kind.value||r.cells[0].textContent===kind.value));if(!r.hidden)n++;}}document.querySelector('#count').textContent=`显示 ${{n}} / ${{rows.length}} 条`;}}q.addEventListener('input',filter);kind.addEventListener('change',filter);filter();</script></html>"""
    (REPORTS / f"{TITLE}.html").write_text(page)
    with (REPORTS / f"{TITLE}.csv").open(encoding="utf-8-sig", newline="") as file:
        assert list(csv.DictReader(file)) == rows
    assert page.count("<tr>") == len(rows) + 1
    print(
        json.dumps(
            {
                "injection_products": len(candidates),
                "counts": counts,
                "latest_card_hints": hints,
                "exported_rows": len(rows),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    export()
