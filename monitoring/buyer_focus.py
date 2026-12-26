"""Read-only priority view of existing P1 rows, independent of the locked banks."""

# Broad categories vs. requests constrained by market, brand, grade or supplier.
SHORT_IDS = ("S111", "S112", "S113", "S114", "S119", "S120")
LONG_IDS = ("S131", "S141", "S134", "S103", "S104", "S135", "S136", "S139",
            "S093", "S094", "S013", "S014", "S005", "S006", "S007")
GEO_IDS = ("G003", "G014", "G002", "G035", "G023", "G039")


def summarize(banks):
    """Use only the public audit. Keep private rankings and leads out of Actions."""
    result = {}
    for label, bank, ids in (("short", "seo", SHORT_IDS), ("long", "seo", LONG_IDS),
                             ("questions", "geo", GEO_IDS)):
        items = banks[bank]["items"]
        if any(items[key]["priority"] != "P1" for key in ids):
            raise ValueError("Review P1 buyer selection")
        result[label] = {
            "ids": list(ids), "total": len(ids),
            "passed": sum(items[key]["technical"] == "passed" for key in ids),
            "matched": sum(items[key]["signal"] == "matched" for key in ids),
            "gaps": [key for key in ids if items[key]["signal"] == "gap"],
            "unknown": [key for key in ids if items[key]["signal"] == "unknown"],
            "failed": [key for key in ids if items[key]["technical"] == "failed"],
        }
    return result


def render(strategy):
    focus = (strategy or {}).get("buyer_focus")
    if not focus:
        return ["## 美加采购重点", "", "本轮未能核验采购词及问答。", ""]
    lines = ["## 美加采购重点", "", "| 对象 | 技术通过 | 正文匹配 | 缺项 | 未核实 |",
             "| --- | --- | --- | --- | --- |"]
    for key, title in (("short", "短尾品类词"), ("long", "长尾采购词"), ("questions", "GEO 采购问题")):
        row = focus[key]
        lines.append(f"| {title} | {row['passed']}/{row['total']} | {row['matched']}/{row['total']} "
                     f"| {len(row['gaps'])} | {len(row['unknown'])} |")
    return lines + ["", "沿用原词库及英法目标页。正文匹配只核对文字线索。"
                    "私有日报另按 7 天和 28 天比较搜索、主动推荐、引用和询盘。", ""]
