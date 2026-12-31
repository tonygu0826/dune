# DUNE 美加采购搜索与询盘

这是多伦多 09:00 唯一日报的私有分析步骤。2026-12-26 起先看美加买家是否能找到相应产品、AI 是否主动推荐并引用 DUNE，以及资料点击和询价是否增长。安全异常仍置顶。保留原日报全部项目，收录和站内词组匹配只作基础监测。不得把私有数据写入仓库、公开工作流、网站或其他对话。统计不完整也照常推送一次。

## 固定范围

以 main 的 [buyer_focus.py](buyer_focus.py) 按 ID 复用 [原始词库](strategy/PLAN.md) 的市场、语言和唯一目标页，保留词库、原 20 个站内测试和所有历史基线。短尾按品类，长尾按品牌、地域、规格或采购条件区分，未测搜索量。禁止自动改词。

| 方向 | 短尾词 | 长尾词 | 采购问题 |
|---|---|---|---|
| 多品牌供应与散装询价 | S111、S112 | S131、S141、S134、S103、S104 | G003、G014 |
| 工业用油及 AW 46 | S113、S114、S119、S120 | S135、S136、S139、S093、S094、S013、S014 | G002、G035 |
| TULUX T700 15W-40 | 沿用品类入口 | S005、S006、S007 | G023、G039 |

从本轮 daily-result.json 的 strategy.buyer_focus 读 short、long、questions。技术通过、正文线索匹配、缺项、未知分开。遇到缺项定位到 banks 对应 ID 的目标页。重用 64 页结果核对英法专题、工业油、AW 46、T700 共八页的实际收录及最近抓取。只按实际部署和抓取时间判断是否有改版后的数据。

## Google 搜索

1. 私有环境用主分支的干净副本，在检出目录外新建本次独立的私有输入与输出目录。先通过 OpenSEO get_project_context 核对 DUNE ENERGY GLOBAL 及 Search Console 的 sc-domain:energydune.com。仅使用已授权的免费只读数据。取 get_search_console_performance 的 type=web、scope=overall、dataState=final、dimensions=["date"] 核实太平洋日期的最新已确认完整日。注明截止日及数据延迟。
2. 分别取截至该日的 7 天、28 天及各自之前相邻的等长窗口，用整段查询，禁止平均每天的位置。各取三种维度，均为 type=web、dataState=final、全设备、无过滤、rowLimit=1000，从 startRow=0 依 hasMore 及 nextStartRow 到末页。复用原日报已取得的同口径文件，保留包含日期和分页标记的结果对象或有序对象数组，不能只保留 rows。不要保存令牌。取不到的文件留缺。
   - q 为 scope=overall、dimensions=["country","query"]。
   - c 为 scope=overall、dimensions=["country"]，国家总计单独报告。
   - a 为 scope=generativeAi、dimensions=["country"]，仅报告曝光及点击，与总体不可加总。
3. 文件名由 q、c、a 加 7、7prev、28、28prev 和 .json 组成，例如 q28prev.json。运行 `python3 -B monitoring/buyer_metrics.py --input 私有输入目录 --output 私有输出目录 --end YYYY-MM-DD`。核实 buyer-metrics.json 的 issues 和两个 periods，可用 buyer-metrics.md 复核。原 visibility.py 的 --openseo-web 仍使用 q7.json 和 q7prev.json。
4. 美、加分报重点短尾和长尾有记录数、曝光、点击、点击率、平均位置及变化，列实际有行的重点词及目标页，其余合并注明无明细。DUNE 品牌词、SINOPEC 厂商品牌词和通用词分列。仅对相同口径比较，位置变化取前期减本期。出现重点词时可免费用相同窗口、相同 Web 最终数据的 country/query/page 明细核对实际落地页与既定目标的偏差，勿用页面均值替代词排名。即时排名单列，只用已有的可核实记录。曝光不足 5 次标小样本。缺行、隐去的查询和缺期不记零。

## AI 主动推荐与引用

1. 仅复用已授权的历史联网回答。按 runId 免费读取 get_ai_visibility_results 与 get_ai_visibility_sources，branded=all，来源按 groupBy=url、ownership=own，逐页核对 nextCursor。禁止新采样、花积分或启用周检。只纳入原问题、平台、市场、语言、时间和回答状态能核验的记录。核对到真实回答后才能判其是否明确推荐 DUNE 作为采购选择。有提及或引用却不能核对原回答时，主动推荐留未知。
2. 在另一个新建私有输入目录内，runs.json 用已核实的 runId 映射到 {"country":"US","language":"en"} 或对应地区语言。每个 runId 的 .results.json 和 .sources.json 保存各响应 data 对象或有序数组，文件名前缀为完整 runId。可选 recommendations.json 按实际回答 observation ID 映射到人工核实的布尔值。排除失败、无回答和重复记录。
3. 运行 `python3 -B monitoring/buyer_ai.py --input 私有回答目录 --output 私有回答输出目录`，默认截至多伦多昨日。核实 buyer-ai.json 的 issues、periods 和 evidence。按国家、平台、语言、是否点名 DUNE 分开报 7 天和 28 天的有效回答分母、主动推荐、提及、来源列表、正文引用，附真实网址，分别报告六题覆盖与缺失。未指定 DUNE 的问题才有主动推荐率。未收集回答时写未测，历史样本单列原日期。只比较同一组问题、相同样本量、证据完整的结果。Google AI 曝光与抓取记录不能替代回答。Bing AI 引用单列。

## 询盘

按 [buyer-sales.md](buyer-sales.md) 仅使用校验通过的 Cloudflare D1 聚合函数，另保留原昨日指标。以多伦多昨日为截止日。列美国和加拿大的访客日、浏览、资料点击、加单、提交、受理、失败及受理率，另列全站入库与通知结果。标注覆盖不足和系统测试。没有可验证的归因关系时，不能声称特定搜索词或 AI 回答促成某笔询盘。不要访问客户明细、注入事件或实际提交表单。

## 车队采购、魁北克需求与参数网址复查

在「美加采购搜索与询盘」内用短行列出以下观察。沿用上面的窗口、来源与隐私要求，保留第一阶段词库、问题、目标页和收录分母。优先复用当日数据，不单独发送或触发工作流。

- 按相邻 7 天和 28 天复用美加 Web 最终查询行，单列 heavy duty lubricants（含连字符拼法）及包含 Longueuil、Boucherville、Repentigny 的法语润滑油采购查询。原词逐行报告，区分词形、市场及实际落地页。只按同一查询、同一国家比较，不把地名当成用户所在地。查不到明细时写明原因。用全站同一轮检查复核 [优化记录](optimization-log.json) 中 2026 年 12 月 30 日与 31 日各自的目标页，按各自实际上线时间统计已重抓、尚未重抓及未知数。关注英法润滑油、重型柴油机油、工业油和询价页的最近抓取，未重抓时不评判改版效果。
- 复用整段页面数据查看英文工业润滑油页的曝光、点击、点击率和平均位置。另看加拿大访客日、加单、开始、提交、失败与受理的变化。说明覆盖时段和测试影响。汇总事件不能代表同一批用户的逐步流失，也不能归到某个页面或查询。
- 仅在已授权的私有环境从 /workspace/DUNE-parameters-watch/baseline.json 读取已观察到的产品旧链接。只接受本站 HTTPS、站点地图中存在的产品路径和单一 items 参数，值限已知型号。核实 GSC 站点后用免费只读 inspect_urls 每批最多 10 个，和 64 个标准页分开检查。按原 URL 核对 indexStatusResult、最近抓取时间及 Google 选定的规范页，分报仍收录、明确排除、未知和是否在 2026 年 12 月 30 日多伦多 01:47:08 已验证 301 后重抓。与固定基线逐页比较。301、替代页或查询行消失均不能证明所有旧链接已退出。清单或授权缺失时注明未测。不要提交索引、生成新组合、记录客户选单、修改正式收录快照或把私有结果上传。
