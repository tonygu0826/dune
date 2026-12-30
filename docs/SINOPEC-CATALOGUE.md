# SINOPEC 产品资料及询价联动

## 资料核对

2026 年 12 月 12 日核对了 BuySinopec Canada 托管、带 Sinopec 署名的七份英文 PDS。各文件第 2 页列示典型数据，第 3 页标注版本日期。

| 等级 | 产品数据表 | 版本 |
| --- | --- | --- |
| SAE 10W-30 | [TULUX T700 E11/CK-4 10W-30](https://buysinopec.ca/cdn/shop/files/PDS_SINOPEC_TULUX_T700_E11_CK-4_10W-30_Diesel_Engine_Oil.pdf?v=11919877391782280349) | 2025-03 |
| SAE 15W-40 | [TULUX T700 E11/CK-4 15W-40](https://buysinopec.ca/cdn/shop/files/PDS_SINOPEC_TULUX_T700_E11_CK-4_15W-40_Diesel_Engine_Oil.pdf?v=3516146409042092817) | 2025-03 |
| ISO VG 32、46、68 | [Sinopec Antiwear Hydraulic Oil L-HM](https://buysinopec.ca/cdn/shop/files/PDS_SINOPEC_Antiwear_Hydraulic_Oil_L-HM.pdf?v=9038076163483841020) | 2017-03 |
| ISO VG 32、46 | [SINOPEC L-HV Low Temperature Anti-Wear Hydraulic Oil](https://buysinopec.ca/cdn/shop/files/PDS_SINOPEC_L-HV_Hydraulic_Oil.pdf?v=11687666509890103085) | 2025-07 |
| ISO VG 150、220、320 | [Sinopec L-CKD Heavy Duty Industrial Gear Oil](https://buysinopec.ca/cdn/shop/files/L-CKD_Heavy_Duty_Industrial_Gear_Oil_-_PDS.pdf?v=17042844797251947850) | 2017-03 |
| NLGI 0、1、2 | [Sinopec Extreme Pressure Lithium Base Grease](https://buysinopec.ca/cdn/shop/files/PDS_-_Extreme_Pressure_Lithium_Fluid_Grease_1.pdf?v=12513748128958986363) | 2017-03 |
| SAE 10W、30、50、60 | [Sinopec TO-4 Heavy Duty Transmission Fluid](https://buysinopec.ca/cdn/shop/files/PDS_TO-4_Heavy_Duty_Transmission_Fluid.pdf?v=2615280488913889362) | 2017-03 |

L-CKD 的技术表第 3 页列出标准。220 和 320 在商品介绍中的黏度指数及 AGMA 版本与技术表有出入。目录仅展示上述 2017 年版典型值，其中黏度指数分别为 93 和 92，未引用 AGMA。以最新适用资料确认实际产品。润滑脂的工作锥入度单位采用 [ASTM D217 第 1.1 节](https://store.astm.org/d0217-21.html) 规定的 0.1 mm。TO-4 只用于相应的重型设备需求，不用作乘用车 ATF 选型依据。

数字只对应所列版本。不同地区、配方和发行时间的同名产品可能有不同数值。不要混用 T700 E9、其他版本的 E11、L-HM HPC 或 HVI 产品资料。这里的 AW 指通常的 L-HM。更新时先核实型号、等级和实际供货市场，再核对厂商文件。包装仅代表客户偏好。DUNE 发布独立编写的双语摘要，询价客户可以另行要求当前 PDS 和适用目的地的 SDS。

## 数据与维护

- `site/sinopec.json` 每个型号使用一个稳定的 slug。维护该型号英法路径的 `site/config.json` 更新日期。产品分类从 `site/enquiry-grades.json` 中的系列映射得出。
- 柴油机油的四项数据依次为 100 °C 运动黏度、150 °C HTHS 黏度、总碱值和开口闪点。AW 液压油依次为 40 °C 和 100 °C 运动黏度、黏度指数和开口闪点。L-HV、L-CKD、TO-4 的前三项与 AW 相同，第四项为倾点。锂基脂依次为 60 次、100 000 次工作锥入度、滴点及 Timken OK 负荷。网页和 PDF 共用 `tools/properties.py` 定义的方法及单位。数据保留原始有效位数。
- `catalogue.js` 提供本地搜索与筛选。详情页通过 GET 传递受限的型号标识 item、包装 pack 和资料选项 pds、sds。个人信息和自由文本不会进入这些链接。询价页在内存中处理语言切换，保留未提交的型号询盘。
- 仅在客户提交表单时调用原有 Worker。包装合并到 quantity，资料勾选仍使用 TDS / PDS 和 SDS，后端无需新增字段。客户收到成功回执后可以发起全新的询价。
- PDF 由独立脚本生成，使用 ReportLab 4.4.9 内置字体及从原始 DUNE 标志渲染的 `site/sheet-logo.png`。浏览器测试需要 Python Playwright 和本机 Chromium。测试通过临时本地 HTTP 服务运行，使用模拟发信回执并阻断外部请求。

在官网源分支根目录执行以下命令。仅核对现有页面和文件时可跳过头两句。

```bash
python3 tools/build_sheets.py
python3 tools/build_site.py
python3 tools/build_sheets.py --check
python3 tools/build_site.py --check
python3 tools/check_seo.py
node --check app.js
node --check catalogue.js
node --check quote-state.js
python3 tools/check_enquiries.py
```

发布时包含 `quote-state.js`、`quote-list.css`、`catalogue.js`、`app.js`、英法 `products/sinopec/` 所有页面、`documents/sinopec/` 中的双语 PDF 和更新后的静态文件。保留原 CNAME、.nojekyll 与服务器配置。资料源文件、脚本、临时请求和文档维护说明不进入发布分支。

## 同一张询价单包含多个型号

客户可以从首页、顶部导航、分类页和手机浮动入口进入清单。清单为空时可直接选择第一个产品，或进入目录。详情页可以加入或移除当前型号，也能单独询价。选型指南、分类及详情页可以直接打开对应系列的等级比较表。比较表与目录共用选择状态。各条目按选择顺序排列，在清单内能直接下载相应语言的摘要。通过产品详情页进入清单时，当前型号排在首位，详情页选择的包装仅带入该行。其余型号分别填写数量及包装，目的地和资料请求适用于全单。已有多项选择时，详情页另设仅询当前产品的链接。

`items` 只传递以逗号隔开的目录标识。目录及表单按当前数据源校验并去重。自由文本、采购量和联系资料只在当前表单中保留。询价表单内切换语言保留草稿。跨页和刷新时只恢复本标签页的产品选择、包装代码和技术资料勾选，客户须在完成浏览后再填写数量和联系方式。每种型号占一行，同一型号需要不同包装时可在备注补充。

邮件服务原有的单组字段对应首个型号和分类，完整清单进入 message。每行列出型号、等级、标准、数量及包装。预览、文本导出和重试共用同一份清单。每行数量及规格限 60 字符。备注可用长度随实际型号、数量、包装和语言动态计算，完整消息最多 5000 字符。超出时阻止提交并显示需缩短的字符数。执行 `python3 tools/check_enquiries.py` 会对单品和多品询价做英法双语离线测试。

## 跨页状态

`quote-state.js` 在各业务页面先于表单和目录脚本加载。构建器由当前目录生成型号白名单。仅在标签页的 `sessionStorage` 中用 `dune.quote.v1` 保存去重的型号、包装选项和 PDS/SDS 勾选状态。姓名、邮箱、公司、数量、收货地和备注均不写入浏览器存储。禁用存储时，站内链接通过网址片段 `#quote=…` 传递型号，已有设备或比较锚点保留在片段开头。

显式分享的有效型号列表优先。浏览器后退和前进时同步最近的清单，防止重新加入已移除的型号。英法空入口 `/mail/#items=` 和 `/fr/mail/#items=` 打开当前清单。含型号的分享链接使用 `#items=aw-46%2Cep-lithium-2`，片段不随 HTTP 请求发送。旧版 `?items=` 仍可读取，浏览器接收后移除该查询参数。普通 `/mail/` 和 `?item=` 仍支持独立询价。多产品请求失败时保留清单，收到匹配的成功回执后清空。直接清空或逐行移除最后一项也会清除本标签页记录。
