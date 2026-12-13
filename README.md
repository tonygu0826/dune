# DUNE ENERGY GLOBAL

能源产品与多品牌润滑油销售企业官网，提供英文与法文界面（EN / FR）。网站向访客提供原生静态 HTML、CSS 和 JavaScript，发布时无需服务器端运行环境。内容源位于 `site/`，通过 Python 构建器生成英法双语页面。

官网：https://energydune.com/

产品入口涵盖乘用车发动机油、重负荷柴油机油、工业润滑油、变速箱与车用齿轮油、润滑脂及能源产品询盘。六类产品桌面单排、小屏横滑；支持按应用筛选，产品和品牌按钮可预填询盘；询盘包含品牌、型号、黏度／稠度、性能规范／OEM 要求、包装数量、目的地及 TDS/PDS、SDS 文件需求。

英文首页为 `/`，法语首页为 `/fr/`，各有完整原始 HTML、规范地址及可抓取的语言互链。页面路径决定语言，不再依赖本地存储；导航、表单、校验提示及询盘导出均已本地化。

页脚提供正式英法隐私政策与使用条款，分别对应 `privacy.html`、`terms.html` 及 `privacy-fr.html`、`terms-fr.html`。使用条款正文与日期保持原样；隐私政策仅按实际语言 URL 与询盘语言处理方式更新相应技术说明及日期。旧 `?lang=en` / `?lang=fr` 地址继续兼容，原生语言入口指向独立静态页面。

## 本地启动

```bash
python3 -m http.server 8000 --bind 0.0.0.0 --directory /workspace/dune
```

在浏览器中访问开发服务的 8000 端口。

首页仅保留产品、品牌、公司简介与联系方式，技术规格集中到询价表单的可选展开项。

首页产品资料栏、润滑油专题和选型指南均可进入英法文产品目录的 `#by-grade` 区域。常用等级及设备提示由 `site/enquiry-grades.json` 维护，目录、各润滑油分类和表单使用同一份数据。等级属于客户询价示例，实际适用性及供货情况须逐项确认。产品分类也提供按 SINOPEC 标签型号发起询价的入口。

询盘页只会从与品类匹配的 `preset` 自动带入品名和等级。包装偏好与数量合并写入原有 `quantity` 字段，邮件服务接口保持不变。修改等级后运行 `python3 tools/build_site.py` 和 `python3 tools/check_seo.py`，核对两种语言及分类入口是否一致。

## SINOPEC 型号目录

英法目录位于 `/products/sinopec/` 和 `/fr/products/sinopec/`。使用 `site/sinopec.json` 统一维护型号及各版 PDS 数据，更新时同时核对[资料来源及测试说明](docs/SINOPEC-CATALOGUE.md)。目录的搜索和系列筛选在浏览器内完成。6 个系列的比较表、产品详情、型号切换和 34 份 PDF 摘要均有静态链接。比较表可以直接选择多个型号，询价单按型号提供包装偏好和对应语言的摘要。

首页和顶部导航可直达 `/mail/?items=` 或 `/fr/mail/?items=`。产品详情和比较表的选择共用同一份清单。手机端选品后显示浮动入口。本标签页仅保留型号、包装和资料勾选，不保存个人信息与数量。维护跨页逻辑时同时运行 `python3 -B tools/check_enquiries.py` 验证单品、多品、退回和切换语言。

## 品牌资产

- 标准 Logo：`assets/dune-logo.svg`
- 深底 Logo：`assets/dune-logo-light.svg`
- 独立图形：`assets/dune-symbol.svg`
- 页面品牌色采用深石油蓝 `#092C34`、深琥珀与金铜，搭配暖浅色产品区。主按钮与重点状态使用克制的琥珀金铜渐变，深色文字配亮度足够的金色底；正文、边框与表单保持清晰对比。
- 官网使用已确认的初版 D 图形（太阳与沙丘）和两行加粗字标。图形三条原路径共用同一深琥珀至金铜渐变；浅底文字为深石油蓝，深底文字为暖金渐变。独立图标与完整 Logo 使用同源图形。
- DUNE 与 ENERGY GLOBAL 保留已确认的粗体字形、字号与字距，并固化为 SVG 矢量轮廓，不再依赖设备字体。副行按 DUNE 字母实际可见轮廓的中心对齐；页眉与页脚引用同一 SVG 组合。
- Logo 显示 DUNE ENERGY GLOBAL，去除标志中的 INC.；法定公司全称仅用于版权信息。首页工业油液影像为生成的示意视觉，不代表某一品牌或实际产品。

## 联系功能与上线

官方邮箱：`info@energydune.com`，已由公司确认用于官网，显示于联系区、页脚及独立询盘页。英法询盘页分别为可直接分享的 `https://energydune.com/mail/` 与 `https://energydune.com/fr/mail/`，打开即能填写；旧 `?lang=` 地址继续兼容，法律页入口保留对应语言。旧 `https://energydune.com/#mail` 地址会自动跳转到独立询盘页。表单提交按钮继续直接发送，不依赖本机邮件应用。

询盘现可填写后直接点击 Send enquiry／Envoyer la demande，通过独立 Cloudflare Worker 与 Resend 发送至官方邮箱。提交过程中防重复点击；相同内容重试保留同一请求 UUID，由服务商幂等处理。仅在后端返回有效接受回执后显示已提交，失败时保留资料并提供重试。复制、下载功能保留。发信子域为 `notify.energydune.com`，密钥仅存于后端；英法隐私页已覆盖表单提交及服务商处理。实现和配置见 `energydune-enquiries/README.md`。

SINOPEC 17 款产品按 6 个系列展示，每个型号有对应的包装示意图和双语技术摘要。其他品牌按具体需求询价。包装图片用于识别产品，不能推断库存或实际交付包装。保留必要的品牌、资质及适用性说明。

已退役 6 个历史文件。产品图片按型号存放于 `assets/sinopec/`，源地址和校验和记录在 `docs/product-images.json`。如需替换，需复核使用许可、标签和具体牌号。官网的公开地址及服务区域在 `site/config.json` 维护。

## 发布

公开抓取配置：根目录 `robots.txt` 明确允许 Meta-WebIndexer、facebookexternalhit，并保持其他爬虫的默认公开访问；其中声明 `https://energydune.com/sitemap.xml`。站点地图列出 64 个规范页面，包括首页、询盘页、润滑油专题、分类总览、六类产品详情、SINOPEC 目录和 17 个具体型号、选型指南、公司介绍的双语版本及四个法律页面，均提供双向语言替代链接；产品、品牌、公司简介、联系信息和法律正文在原始 HTML 中可读。每种语言使用独立规范地址，不把页面片段或查询参数加入 sitemap。允许抓取并不保证任何平台收录、排名或引用。

GitHub Pages 从远端 `gh-pages` 分支根目录发布，必须保留该分支已有的 `CNAME`（`energydune.com`）和 `.nojekyll`。发布前先读取最新远端提交，以其为父提交，明确选择网站文件；不要上传 `.local/`、询盘导出、测试结果或 `.git/`。不要以本地初始 `work` 分支强推覆盖线上分支。

## 行业术语参考

- [Mobil 工业润滑产品](https://www.mobil.com/en/lubricants/for-businesses/industrial/lubricants)
- [Mobil DTE 25 Ultra 产品资料与批准表述](https://www.mobil.com/en/lubricants/for-businesses/industrial/lubricants/products/products/mobil-dte-25-ultra)
- [Chevron 润滑产品](https://www.chevronlubricants.com/en_us/home.html)
- [ENEOS 润滑产品](https://www.eneos.co.jp/english/products/lubricants/)
- [TotalEnergies 润滑油](https://lubricants.totalenergies.com/)
- [API 发动机油性能类别](https://www.api.org/products-and-services/engine-oil/eolcs-categories-and-classifications/oil-categories)

仅参考类别和术语，未复制品牌图片、标识或产品性能宣传。


## SEO / AI 搜索维护

内容分层、结构化实体、双语路径、技术引用、抓取策略、IndexNow 与站长平台接入说明见 [docs/SEARCH-VISIBILITY.md](docs/SEARCH-VISIBILITY.md)。账户持有人已确认 Google 站点验证和 sitemap 提交成功，Bing 已从 Google 导入成功；这些接入结果不代表已取得收录、排名或 AI 引用，实际数据需登录对应后台查看。

```sh
python3 -m pip install -r tools/requirements-site.txt
python3 tools/build_site.py
python3 tools/build_site.py --check
python3 tools/check_seo.py
node --check app.js
```

修改 `site/` 内容源再构建；不要手改生成后的 HTML 或 `app.js`。生成结果保持静态发布，后端发信与 MCP 工具实现不受构建器影响。

美国与加拿大为目前明确的目标客户市场。英文 `/lubricants/` 和法文 `/fr/lubrifiants/` 作为汽车及工业润滑油专题，与分类目录和选型指南互链。目标包括普通搜索与联网AI引用；可重复的查询观察方法见 [docs/AI-SEARCH-MEASUREMENT.md](docs/AI-SEARCH-MEASUREMENT.md)，不把技术部署或单次AI回答等同于稳定排名。

### 发布安全与回退

在源代码分支提交候选版本后，先刷新 gh-pages 的远端跟踪引用，核对待发布版本和父提交。以下命令仅生成仓库外的发布清单与备份。

```sh
git fetch origin refs/heads/gh-pages:refs/remotes/origin/gh-pages
parent=$(git rev-parse origin/gh-pages)
python3 -B tools/verify_release.py --parent "$parent" --out "../dune-release-$(git rev-parse HEAD)"
python3 -B tools/check_enquiries.py
python3 -B tools/check_readability.py
```

- 改动样式后重建页面，以便按文件内容更新 CSS 版本号。使用 Playwright 与 Chromium 离线检查英法页面在手机、窄屏电脑和宽屏电脑上的实际字号、导航及按钮布局。
- 核对 release.json 所列源版本、父提交、ZIP 校验值和改动范围。公开路径增删、域名和验证配置变化需单独审核。脚本不发布文件。
- 页面构建时自动生成 CSP、来源策略和带版本标识的 SHA-384 脚本摘要。只允许两种语言的询盘页连接既有邮件服务。仅用模拟收件方式进行交互回归。
- 取最新的 gh-pages 作为父提交，按 deploy.paths 从已检查的源提交同步文件，包括删除确认退役的路径。逐一比对暂存文件与 published-sha256.json。若期间正式分支有更新，重新核验并备份。普通推送后确认 Pages 成功，复查线上页面、资源及服务。
- 如需回退，在最新 gh-pages 上用 git revert 撤销对应发布提交，复核域名和已知正常文件后正常推送。保留后续合法提交，禁止强推、删除分支或将 ZIP、清单与检查工具发布到站点。


#### 增删公开页面或资料

路径集合不变时无需审核单。扩充产品、发布新版资料或移除旧页面时，核对当前 gh-pages 的完整提交号。在源分支将 `site/release-paths.json` 与变更一起提交。以下示例中的父提交号应替换为本次核对值。

```json
{
  "parent": "<gh-pages 的完整提交号>",
  "added": ["documents/sinopec/example-en.pdf", "products/sinopec/example/index.html"],
  "removed": []
}
```

两个数组均必填，使用仓库相对路径，按字典序排列，不得重复。增删清单必须与本次实际差异完全一致。退役文件也须从源分支移除。文件范围限于既有公开栏目、指定静态资源和 SINOPEC 双语 PDF。新增顶级栏目时需单独审查并更新路径规则。审核单不进入网站。每次变更以核对过的父提交为准，旧审核单不能批准后续变更。

ZIP 按上版正式文件逐一校验。release.json 单列 added、removed，deploy.paths 包含增加、修改、删除的全部路径。在指定父提交的干净发布工作区使用 `git restore --source="$source" --staged --worktree --pathspec-from-file="$out/deploy.paths"`，其中 source 为已核对的源提交号，out 为本次输出目录。默认同步会删除源提交里不存在的退役文件。清单为空时无需发布。提交前确认暂存区完整文件集合及哈希与 published-sha256.json 一致。

### 邮件和统计

通用询价、批量清单与直接发邮件各自独立。询盘库、邮件状态和匿名汇总统计由 `codex/enquiry-email-service` 上的两个独立 Worker 处理。网站分支只包含浏览器代码。提交失败保留重试、复制、下载及直接联系入口。

英法询盘页默认向 `https://energydune.com/api/enquiries` 提交表单，汇总统计仅发往 `https://energydune.com/api/analytics`。在 2026-12-16 05:00 UTC 前，每次新询盘首次提交时向主域询盘接口发送无正文的 HEAD 请求。仅当确认原站 GitHub Pages 直接返回 404，且响应有 GitHub 请求 ID、没有 CF-Ray 时，改用原询盘 Worker。其他情况及探测超时均选主域。每次用户提交仅发送一次 POST，不自动重投。

用 `python3 -B tools/check_dns_transition.py` 离线核验过渡逻辑。截止后浏览器自动停止探测和使用旧地址，仍需在发布版本中删除临时逻辑和两页 CSP 中的旧地址，并同步更新相关检查。

更改统计或接收端点时同步核对英法隐私页面、CSP、构建检查及 main 分支的安全监测。统计服务故障不能拦截询盘。请勿向公开报告或仓库写入真实询价、访问统计及密钥。
