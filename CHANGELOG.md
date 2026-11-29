# 更新日志

### [v2.1.0] - 2026-11-29

- 重写聊天和命令的链接识别：去掉句末标点与多余右括号，保留链接自身的配对括号、中文路径、查询和片段，按消息顺序截图。
- 重写无协议头识别：保留默认关闭的设置，启用后支持短域名、端口、国际化域名、标准 IPv4/IPv6、`localhost` 和 `//` 写法。以离线 IANA 根区快照筛选裸域名，避免把小数、常见版本号和邮箱当作链接。未知顶级域名可显式加上 `http://` 或 `https://`。
- 统一截图和正文工具的 URL 校验。访问规则匹配实际主机，支持国际化域名与可选端口；HTTP 正文请求逐跳检查，默认继续拦截本地与内网字面地址。
- `www` 合并仅用于批内去重，不再改写截图地址或跨主机共享缓存。保留路径末尾的 `/`；升级后部分旧缓存不会再命中，不会删除旧缓存文件。

---

### [v2.0.2] - 2026-11-29

- 移除插件对单张截图的 1000 万像素限制，长网页可继续尝试整页截图。
- 使用真实 Chrome 验证可生成 `1280 × 31327` 的整页截图；浏览器、内存和聊天平台的限制仍然适用。
- 截图响应超过 DevTools 传输上限或截图命令超时时，记录具体原因，不换实例重复截图。

---

### [v2.0.1] - 2026-11-29

- 修复无协议头链接识别把小数、纯数字后缀的版本号等误当成网址的问题，保留正常域名和有效的 IP 地址。
- 恢复截图失败只记录日志、不向聊天发送错误详情的行为。批量截图仍发送成功的图片，截图工具的失败摘要只返回给模型。
- 移除插件消息、诊断提示和仓库文档中的 Emoji，保留纯文字状态说明。

---

### [v2.0.0] - 2026-11-28

#### 重新定位：网页截图插件

截图成为插件默认能力，正文仅通过专用工具按需获取。显示名统一为「网页截图插件」，内部 ID `astrbot_plugin_web_analyzer`、仓库路径和数据目录不变，支持原位升级。最低兼容 AstrBot 4.27.0。

- **问题修复（内测反馈）**
  - 修复自动识别与 `/网页截图` 路径崩溃：`_run_and_deliver` 在重构中丢失了生成器语义，`async for` 迭代协程抛出 `TypeError`。
  - 修复助手工具截图不显示：宿主不会派发工具 handler 中 yield 的消息结果，工具路径改为显式发送图片与结果卡片。
  - 修复直接发送路径的结果卡片崩溃：`ViewResult` 不是消息链，不能交给 `context.send_message`；卡片改经宿主管线同款的 `emit_view` 通道发送，失败时静默跳过卡片（原图不受影响）。
  - 修复 `capture_webpage` 工具绕过 URL 校验的问题：工具现在与命令、自动识别共用格式校验、SSRF 防护和访问规则，被拒绝的链接向模型逐条反馈。
  - 新增「访问规则 → 允许访问本地与内网地址」开关（默认关闭）：开启后可截图或读取 `127.0.0.1`、`192.168.x.x`、`localhost` 等本地/内网地址；同时把 `localhost` 域名纳入默认拦截，堵住按域名绕过的缺口。
  - 修复面板「清空缓存 / 删除」按钮无响应：宿主 iframe 的 sandbox 不含 `allow-modals`，`window.confirm` 被静默忽略；改为页面内确认对话框。
  - 修复截图预览遮罩在页面加载时常驻显示（`hidden` 属性被 `display: grid` 覆盖）。

- **功能删减**
  - 移除插件内置的模型总结、翻译、输出决策、提示词、分析模板、长文折叠、分析统计和报告导出；完整移除特定内容提取（配置、解析分支和输出拼装）。
  - 移除 `LLMTOOL` 模式、工具策略、插件级工具开关、全局回复类型和截图总开关；清理旧工具、缓存预加载、正文哈希索引和面板配置编辑接口。
  - 退役 `/分析`、`/总结`、`/web_export` 命令；`/网页分析` 保留为截图兼容别名。
- **配置重写与迁移**
  - `_conf_schema.json` 按「触发与发送、截图、访问规则、缓存、浏览器与网络」重新组织；视口、整页、格式和等待策略优先展示，代理、资源上限及正文抓取参数放入高级分组（默认折叠）。
  - 首次加载时自动迁移旧配置：代理、User-Agent、截图尺寸与等待、访问规则和缓存限制；旧配置为手动、仅分析或关闭截图时，迁移后使用手动截图。
  - 旧截图缓存继续可见（面板中标记「旧版」），历史导出文件留在原目录。
- **截图与工具**
  - 自动识别与 `/网页截图` 共用同一条截图流水线，支持单条和批量；批量受并发上限约束。
  - 截图继续复用系统 Chrome、Edge 或 Chromium 的 CDP 连接，统一浏览器借还、取消和异常重试；缓存按 URL 与截图参数联合命中，修复缓存有效期重复换算。
  - 截图时读取页面标题与最终地址，用于缓存列表、结果卡片与工具返回。
  - 用 AstrBot 原生工具注册机制只提供两个新工具：`capture_webpage(urls)` 将原图发送一次并向模型返回逐条结果；`get_webpage_content(url)` 返回最终 URL、标题和有长度上限的可读正文。工具由宿主的人格和工具权限管理，已选旧工具的人格需改选。
  - 单独重写正文抓取：默认以宿主提供的 `httpx` 流式读取，保留浏览器渲染方式；两种方式共用 URL 与跳转校验，限制响应大小和处理时间，只输出标题与可读正文。插件依赖仅声明 `beautifulsoup4` 和 `lxml`。
- **Page 与 ChatUI**
  - 管理面板重做为「截图概览、截图缓存、访问规则、浏览器诊断」四个页签；概览突出自动截图和浏览器状态，缓存支持预览、搜索和清理，规则页展示生效配置及原生配置入口；侧栏显示「网页截图插件」。
  - 面板跟随宿主深浅主题；桌面紧凑工具栏与并排布局，窄屏单列，覆盖加载、空列表、失败重试和键盘操作。
  - 支持交互视图的新版 ChatUI 使用截图结果卡片，展示来源链接和缩略图，原图通过图片附件交付；AstrBot 4.27.0、QQ 和 Telegram 使用常规图片消息。
- **其他**
  - 截图交付改为内存直发（base64），移除截图临时文件及其后台清理任务（修复旧版临时文件泄漏）。
  - 新增语言资源 `.astrbot-plugin/i18n/zh-CN.json`、`en-US.json`。
- **测试**
  - 重写测试套件：配置迁移 35 项断言、URL/域名规则、缓存键与 LRU、正文抓取校验、截图流水线并发与缓存、只读面板 API、前端渲染（Node）。
  - 127 项 Python 测试与 7 项 Node 测试通过；7 项本机 Chrome 集成测试通过（重定向、动态渲染、并发上限、实例故障重试、Cookie 隔离、带认证代理）。

#### 文件修改

- `core/screenshot.py`（新）- 实例池、截图、渲染、诊断（自 `analyzer.py` 迁出并裁剪）
- `core/content_fetcher.py`（新）- httpx 流式 / 浏览器渲染正文抓取
- `core/capture_pipeline.py`（新）- 共用截图流水线与结果整理
- `core/urls.py`（新）- 链接提取、校验、规范化与域名规则
- `core/messaging.py`（新）- 提示消息发送与撤回
- `core/cache.py`、`core/config_loader.py`、`core/constants.py`、`core/error_handler.py`、`core/__init__.py` - 重写
- `core/browser.py` - 不变
- 删除 `core/analyzer.py`、`llm_analyzer.py`、`message_handler.py`、`command_handlers.py`、`result_formatter.py`、`plugin_helpers.py`、`utils.py`、`screenshot_temp_manager.py`
- `main.py` - 重写为截图插件入口（命令、工具、交付、只读面板 API）
- `_conf_schema.json`、`metadata.yaml`、`requirements.txt` - 重写
- `views/dashboard/`（自 `pages/` 迁移）、`views/screenshot_card/`（新）、`.astrbot-plugin/i18n/`（新）
- `README.md`、`wiki/`、`tests/` - 重写或适配

---

### [v1.7.3] - 2026-11-27

- 修复页面在 `DOMContentLoaded` 前跳转时，截图和浏览器抓取仍等待旧文档并超时的问题。
- 主文档传输失败时报告 Chromium 的网络错误。导航超时日志包含当前等待阶段和已收到的生命周期事件。
- 浏览器请求在 User-Agent 留空时使用浏览器默认值，并继续使用已保存的 User-Agent。
- 修复错误日志中的空回溯，并将 WebUI 面板资源纳入发布包。
- 将移动端面板的底部导航文字从 10px 调整到 11px，较长的标签可在窄屏上换行。
- 通知采用统一的 1px 边框，保留成功、错误和信息三种状态色。
- 显式声明侧栏视图标题「网页分析插件」，避免宿主回退到目录名 `dashboard`。

---

### [v1.7.2] - 2026-11-26

#### 浏览器检测与并发稳定性修复（Issue #59）

- **浏览器检测加固** (`core/browser.py`, `core/analyzer.py`)
  - Linux 固定路径检测补齐 `/usr/bin/google-chrome`、`/usr/bin/microsoft-edge`、`/usr/bin/chromium` 等常见位置，`PATH` 不含系统目录的容器也能找到浏览器
  - 检测结果并发共享：首次并发的多个请求只执行一次检测（加锁 + 类级别缓存）
  - 检测失败时记录警告日志，列出每个候选位置的检查结果和当前 `PATH`，便于容器内排障
  - `shutil.which` 命中的路径按真实路径（`realpath`）比对启动失败记录：别名（如 `chromium` 与 `chromium-browser` 指向同一二进制）不会被重复尝试
- **浏览器实例总量上限** (`core/analyzer.py`)
  - 新增 `max_browser_instances` 配置（默认 3，范围 1-10），统一限制启动中、使用中和空闲实例的总量；达到上限的请求等待空闲实例而非无限启动新进程，等待超时返回明确的资源繁忙错误
  - 调小上限立即生效：自动关闭超出的空闲实例；浏览器管理状态和 `/web_browser` 命令显示当前实例数与上限
- **启动失败分类与可观测性** (`core/browser.py`)
  - 浏览器进程以错误码退出或无法执行（缺少依赖库、沙箱限制、权限不足）归类为 `BrowserExecutableError`，该浏览器暂时跳过（10 分钟冷却），提示中附带浏览器 stderr 的最后一条日志
  - 慢启动、信号终止（OOM kill 等）视为临时故障，不跳过、下次重试
  - DevTools 连接意外断开时记录警告，包含断开原因与浏览器进程退出状态（如 "was killed by signal 9"）
  - 启动失败的浏览器在沙箱/代理配置变化或插件重载后立即重试
- **截图重试策略统一** (`core/analyzer.py`)
  - 新增 `screenshot_retry_count` 配置（默认 1，范围 0-3）：仅当故障指向浏览器实例本身（断连、命令超时、进程退出）时更换实例重试；页面自身的问题（加载失败、内容超限）不重试
  - 池中实例与新建实例采用相同的恢复策略，替换原先"池中实例重试一次、新实例不重试"的不一致行为
- **CDP 稳定性** (`core/browser.py`)
  - 页面创建超时从固定 15 秒改为跟随实例命令超时配置，慢速容器不再频繁触发 `Target.createTarget` 超时
  - 区分导航命令无响应（实例故障）与页面加载超时（页面问题），后者不再触发实例重试
- **并发与清理加固**（PR #60 审查修正）
  - 消除名额登记后的可取消间隙：残留清理移至占位前、失效实例关闭移至登记前，任务取消不再永久占用实例名额
  - 截图成功后的实例清理失败不再吞掉已生成的截图，仅记录警告并释放名额
- **配置同步**：`_conf_schema.json` 新增「失败重试次数」（网页截图组）与「最大实例数」（浏览器设置组），控制台保存后立即生效
- **文档**：FAQ 补充浏览器检测失败、实例上限等待、DevTools 断连的排查条目

#### 文件修改

- `core/browser.py` - 检测候选与诊断日志、启动失败分类（stderr 采集）、断连报告、页面创建超时策略
- `core/analyzer.py` - 检测并发共享、实例总量上限与等待复用、启动失败冷却、统一重试策略
- `core/config_loader.py` - 新增 `screenshot_retry_count`、`max_browser_instances` 配置加载
- `main.py` - 插件重载时重置浏览器会话、传入新配置、`/web_browser` 状态显示实例上限与跳过信息
- `_conf_schema.json` - 新增两个配置项
- `pages/dashboard/app.js` - 实例池状态显示空闲/总数/上限与跳过提示
- `tests/test_browser.py` - 新增启动分类、实例上限、重试策略、检测共享等单元测试（41 项）
- `tests/test_browser_runtime.py` - 新增真实浏览器并发上限与实例故障重试集成测试（5 项）
- `metadata.yaml` / `main.py` / `pages/dashboard/index.html` - 版本号 1.7.1 → 1.7.2

#### 验证

- 71 项 Python 单元测试通过（含 17 项变异测试验证新守卫均被测试覆盖）
- 5 项本机 Chrome 集成测试通过：并发 4 路截图仅启动 2 个浏览器进程；实例故障后更换实例重试成功
- 变更文件 Ruff check / format 通过；变更版本号文件（`main.py`、`metadata.yaml`）已同步

---

### [v1.7.1] - 2026-11-12

#### 审计整改：统一使用 AstrBot 标准数据路径

- **持久化位置修正**：磁盘缓存、临时截图与分析结果导出不再写入插件目录下的 `data/cache`、`data/temp`、`data/`，统一改为 AstrBot 标准路径 `data/plugin_data/astrbot_plugin_web_analyzer/{cache,temp,exports}`，随插件更新保留并纳入用户数据迁移与审计
- **日志规范修正**：`core/cache.py` 与 `core/screenshot_temp_manager.py` 移除 try/except 回退分支中的 Python 内置 `logging` 导入，logger 统一从 `astrbot.api` 获取
- **旧数据迁移**：启动时已将既有 `data/cache` 下的缓存文件迁移至新路径，避免历史数据丢失

#### 发送可靠性增强

- **发送重试机制**：新增「发送重试」配置组（`send_retry_count`、`send_retry_delay_s`），所有消息发送路径（截图、文字、合并转发）均支持指数退避重试，缓解 Telegram 等平台偶发的网络超时问题
- **提示消息开关**：「消息撤回」组新增 `enable_processing_message`，可关闭“正在分析...”提示消息，分析完成直接发送结果，减少消息噪音

#### 配置清理

- **修复重复配置**：移除 `config_loader.py` 中重复的「消息撤回」配置段，避免 Dashboard 重复渲染

### [v1.7.0] - 2026-11-11

#### 重要变更：移除 Playwright 依赖

- **浏览器驱动全面替换为系统浏览器 CDP 直连** (`core/browser.py` 新增, `core/analyzer.py`)
  - 新增轻量 CDP（Chrome DevTools Protocol）驱动模块，直接启动系统已安装的 Chrome / Edge / Chromium 无头进程，通过 WebSocket 通信
  - 移除 `playwright`、`pyee` 依赖（约 50MB 安装包 + 数百 MB 浏览器下载），仅新增纯 Python 轻量依赖 `websockets`
  - 不再需要 `pip install playwright` 和 `playwright install chromium`，未检测到系统浏览器时给出明确提示
  - 系统浏览器检测（`detect_system_browser`）迁移至 `core/browser.py`，结果类级别缓存共享
- **浏览器实例池保留**：复用机制、30 分钟空闲回收、按内存占用动态缩容等行为不变
- **截图能力**：保留视口设置、固定/网络空闲/智能等待策略、全页截图、JPEG/PNG 质量控制和裁剪；单张截图上限为 1000 万像素，超限明确报错；渲染 HTML 上限为 800 万字符
- **资源隔离与清理**：每个请求使用独立浏览器上下文；成功后归还实例池，失败或取消时关闭实例；卸载插件会关闭在用和启动中的实例，不通过命令行前缀批量结束进程
- **并发兼容**：共享 HTTP 客户端按引用计数释放，避免并发请求相互关闭客户端；导航等待匹配当前 frame/loader，避免空白页事件提前结束等待
- **认证代理**：拆分地址与凭据，仅对代理认证挑战发送用户名和密码
- **`/web_browser` 命令语义更新**：状态显示系统浏览器检测结果；`uninstall` 改为清理旧版本 Playwright 下载的浏览器残留文件
- **`fetch_mode` 配置兼容**：选项值 `playwright` 自动映射为新的 `browser`，旧配置无需迁移；Dashboard 同步更新
- **附带修复**：截图失败重试路径中新建浏览器实例的泄漏隐患（原实现重试成功后 playwright driver 被过早 stop）

#### 配置与即时生效

- 控制台支持编辑全部 63 项配置，保存后立即应用于后续请求，无需重载插件。
- 配置按“链接与分析、模型与翻译、输出与截图、消息与会话、网络与资源”重排，精简字段说明并补充中文选项名；保留原有字段路径、默认值及取值约束。
- 配置更新按完整路径校验类型、范围和选项；无效批次不保存，保存失败不改变运行设置，应用失败时尝试恢复原配置。
- 代理配置不回显已保存的凭据，支持保留、替换和清除；配置文件仍以明文保存。
- 网络参数变更后，新请求使用新连接设置，执行中的请求可使用原连接完成。浏览器启动参数变更后，关闭不兼容的空闲实例，在用实例完成后退出。
- 并发上限可在请求执行期间调整，不替换正在使用的并发控制对象；缓存容量、有效期、预加载和内存监控同步更新。
- 配置变化后跳过不匹配的旧分析缓存，避免继续返回旧模型、提示词或输出设置的结果。

#### 控制台、图标与文档

- 重做 `pages/dashboard/`，采用 Material 风格布局、SVG 导航图标和简短状态文案，移除装饰性 Emoji，适配明暗主题和手机布局。
- 配置页增加未保存标记、离开及刷新提醒，保留保存请求期间继续编辑的内容；数字字段以正确的数值类型提交。
- 新增可编辑的 `logo.svg`，以页面与叶片造型替换原有电路、放大镜图案，同步更新 `logo.png` 和控制台图标。
- 精简 README，保留安装、常用命令、控制台及浏览器依赖说明；同步更新配置指南中的保存与生效方式。

#### 修复与验证

- 修复旧格式配置首次通过控制台部分更新时，其他设置可能回退为默认值的问题。
- 修复截图裁剪配置读取路径不匹配，以及混合模式、模型工具模式被自动分析开关提前拦截的问题。
- 将翻译、结果模板、模板格式、折叠和统计选项接入实际处理流程，并统一缓存有效期的分钟与秒换算。
- Dashboard 接口改用 `astrbot.api.web`；卸载时清理各代 HTTP 客户端和内存监控任务。
- 验证通过：44 项 Python 单元测试、3 项本机 Chrome 集成测试、7 项前端行为测试，以及变更文件的 Ruff、配置兼容性和图标格式检查。
- 浏览器实测覆盖全部配置表单、保存操作、主题切换及 390px 手机布局；验证使用隔离数据，未修改实际机器人配置。

#### 文件修改

- `core/browser.py` - 新增 CDP 浏览器驱动（进程管理、DevTools WebSocket 通信、页面导航/渲染/截图、系统浏览器检测、残留临时目录清理）
- `core/analyzer.py` - 移除 Playwright 安装管理与启动逻辑（约 770 行），抓取/截图/实例池改为调用 `core/browser.py`
- `main.py` / `core/command_handlers.py` - `/web_browser` 命令与帮助文本更新
- `_conf_schema.json` - `fetch_mode` 选项 `playwright` → `browser`；浏览器设置说明更新
- `requirements.txt` - 移除 `playwright`、`pyee`，新增 `websockets`
- `pages/dashboard/` - 浏览器状态卡片与操作文案更新
- `README.md` / `wiki/` - 依赖、技术栈、常见问题文档同步更新
- `metadata.yaml` - 版本号 1.6.6 → 1.7.0

---

### [v1.6.6] - 2026-06-02

#### 安全增强

- **新增配置 API 选项值白名单校验** (`main.py`)
  - `_api_config_update` 新增 `options` 约束验证，`select` 类型字段（如 `fetch_mode`、`sandbox_mode`、`analysis_mode` 等）仅接受 `_conf_schema.json` 中定义的合法选项
  - 防止攻击者通过 API 直接提交非法选项值导致功能异常

#### 代码重构

- **Schema 字段映射改用完整路径作为键** (`main.py`)
  - `_collect_schema_ranges` 使用完整路径（如 `消息管理.合并转发.group`）替代扁平字段名作为 `field_map` 键，消除不同层级同名字段的潜在键冲突
  - 同步收集 `options` 约束，为选项校验提供数据源
- **Schema JSON 缓存机制** (`main.py`)
  - 新增 `_load_schema()` 方法，首次调用后将 schema 缓存到实例属性 `_cached_schema`
  - `_api_config_schema` 和 `_load_schema_field_map` 共用缓存，避免每次 API 调用重复读取磁盘
- **移除 `_validate_value_range` 未使用的 `attr_name` 参数** (`main.py`)
  - 该参数从未在方法体中使用，移除后调用方同步更新
- **重命名缓存清理方法** (`core/cache.py`)
  - `_cleanup_legacy_cache_files` → `_cleanup_stale_cache_files`，准确反映实际行为：清理所有过期的孤立缓存文件（包括旧版 MD5 文件和因 `preload_count` 限制未加载但已过期的 SHA-256 文件）

#### 接口改进

- **`_safe_float` 的 `default` 参数恢复为必填** (`core/config_loader.py`)
  - 移除 `default=None` 默认值，返回类型从 `float | None` 收窄为 `float`
  - 强制新调用方显式传入默认值，避免忘记处理 `None` 返回值导致下游类型错误

#### 文件修改

- `main.py` - 新增 `_load_schema()` 缓存方法、`_collect_schema_ranges` 改用全路径键并收集 `options`、`_validate_value_range` 移除无用参数、`_api_config_update` 新增选项校验
- `core/cache.py` - 重命名 `_cleanup_legacy_cache_files` → `_cleanup_stale_cache_files`，更新文档注释
- `core/config_loader.py` - `_safe_float` 的 `default` 参数改为必填，返回类型收窄

---

### [v1.6.5] - 2026-06-02

#### 新功能

- **管理面板新增配置编辑功能** (`pages/dashboard/`, `main.py`)
  - 配置页面从只读视图升级为完整的可编辑表单
  - 根据配置项类型自动渲染对应的输入控件：
    - `bool` → 开关（toggle switch），带实时状态标签
    - `int` / `float` → 数字输入框（支持最小/最大值约束）
    - `string` + 选项 → 下拉选择框
    - `text` → 多行文本框
    - `string` → 普通文本输入
  - 每个配置子分组提供独立的「保存」和「重置」按钮
  - 修改未保存的配置项显示视觉标记（颜色变化 + 指示器）
  - 仅提交实际变更的字段，减少不必要的写入

- **新增配置编辑 API 端点** (`main.py`)
  - `GET /dashboard/config/schema`：读取 `_conf_schema.json`，递归遍历嵌套结构，合并当前运行值，返回结构化的表单 schema
  - `POST /dashboard/config/update`：接收配置更新，自动类型转换（bool/int/float/list），同步更新实例属性与配置文件
  - 支持列表类型配置（如 `extract_types`）与文本格式的双向转换

#### UI 改进

- 配置页面采用卡片式分组布局，与 `_conf_schema.json` 的分组结构一致
- 新增配置表单相关 CSS 样式（约 190 行），包含输入控件、开关、下拉框、多行文本框等
- 移动端响应式适配：配置字段在小屏幕下切换为单列布局
- 侧边栏导航文本从「配置信息」更新为「配置编辑」

#### 文件修改

- `main.py` - 新增 `_api_config_schema`、`_api_config_update`、`_collect_schema_fields`、`_build_config_field`、`_set_nested_config` 方法及 `_SCHEMA_KEY_TO_ATTR` 映射
- `pages/dashboard/app.js` - 重写配置页面为可编辑表单，新增 `renderConfigForm`、`renderConfigSection`、`buildFieldInput`、`saveConfigSection`、`resetConfigSection` 等函数
- `pages/dashboard/index.html` - 更新配置页面结构与导航文本，版本号升级至 v1.6.5
- `pages/dashboard/style.css` - 新增配置表单样式，替换旧的只读视图样式
- `metadata.yaml` - 版本升级至 v1.6.5

---

### [v1.6.4] - 2026-05-15

#### 新功能

- **新增浏览器管理命令** (`main.py`, `core/analyzer.py`, `core/command_handlers.py`)
  - 新增 `/web_browser` 命令（别名：`/浏览器管理`、`/网页浏览器`），仅管理员可用
  - 支持查看浏览器安装和运行状态（安装路径、安装时间、浏览器类型、安装目录大小、实例池数量等）
  - 支持卸载浏览器（关闭所有浏览器实例、删除浏览器安装目录、清理安装状态文件）
  - 新增 `get_browser_status()` 方法：获取浏览器安装和运行状态信息
  - 新增 `uninstall_browser()` 方法：完整的浏览器卸载流程，含并发保护和权限错误处理

- **改进浏览器安装路径查询** (`core/analyzer.py`)
  - `_get_browser_install_path()` 新增 `ensure_exists` 参数，查询状态时不再自动创建目录

#### Bug修复

- **修复浏览器检查标记作用域错误** (`core/analyzer.py`)
  - 将 `_playwright_browser_checked` 从实例属性改为类级别属性
  - 此前多个 `WebAnalyzer` 实例会各自重复执行浏览器检测，导致不必要的重复检查

#### 代码重构

- **全局代码格式化** (`core/analyzer.py`, `core/command_handlers.py`, `core/config_loader.py`, `core/message_handler.py`, `core/plugin_helpers.py`, `core/utils.py`, `main.py`)
  - 统一应用 Ruff 代码格式化规范
  - 长行拆分、引号统一、元组/字典/参数换行格式优化

#### 文档

- **更新命令文档** (`wiki/Commands.md`)
  - 新增浏览器管理命令的使用说明和示例

#### 文件修改

- `main.py` - 新增浏览器管理命令处理器、版本升级至 v1.6.4
- `core/analyzer.py` - 新增浏览器状态查询和卸载方法、修复浏览器检查标记作用域
- `core/command_handlers.py` - 新增浏览器管理命令文档
- `core/config_loader.py` - 代码格式化
- `core/message_handler.py` - 代码格式化
- `core/plugin_helpers.py` - 代码格式化
- `core/utils.py` - 代码格式化
- `metadata.yaml` - 版本升级至 v1.6.4
- `wiki/Commands.md` - 新增浏览器管理命令文档

---

### [v1.6.3] - 2026-05-05

#### Bug修复

- **修复页面导航超时硬编码** (`core/analyzer`)
  - 将 `page.goto()` 的硬编码超时 `60000ms` 改为使用实例配置 `self.timeout * 1000`，使页面加载超时与用户配置的超时时间一致
  - 此前无论用户如何配置超时时间，页面导航始终使用 60 秒固定值
- **改进截图失败错误信息** (`core/message_handler`)
  - 截图失败时的错误描述从简单的"截图生成失败"改为"截图生成失败：页面可能加载超时或渲染异常"，便于用户诊断问题

#### 文档

- **重构插件开发文档目录结构** - 重新组织 `.sakura/docs/` 下的开发文档

#### 文件修改

- `core/analyzer.py` - 页面导航超时改用实例配置
- `core/message_handler.py` - 改进截图错误信息描述
- `metadata.yaml` - 版本升级至 v1.6.3

---

### [v1.6.2] - 2026-04-23

#### 安全增强

- **新增浏览器沙箱模式配置** (`core/analyzer`, `_conf_schema.json`, `core/config_loader.py`, `core/utils.py`)
  - 新增 `sandbox_mode` 配置项（基础设置 > 浏览器设置），支持三种模式：
    - `auto`（默认）：自动检测容器/root/namespace 环境，动态决定是否禁用沙箱
    - `always_disabled`：始终禁用沙箱（等同旧版行为）
    - `always_enabled`：始终启用沙箱（仅在安全环境可用）
  - 消除 `--no-sandbox` 和 `--disable-setuid-sandbox` 的硬编码
  - 新增 `is_container_environment()` 工具函数，检测 Docker/Kubernetes/root用户/用户命名空间/systemd-nspawn 环境
  - 提取 `_build_browser_launch_args()` 方法，统一所有浏览器启动位置的参数构建

#### 文件修改

- `core/utils.py` - 新增 `is_container_environment()` 环境检测函数
- `_conf_schema.json` - 新增「浏览器设置」子类别含 `sandbox_mode` 配置项
- `core/config_loader.py` - 加载 `sandbox_mode` 配置并校验有效性
- `core/analyzer.py` - 新增沙箱控制逻辑，消除两处硬编码启动参数
- `main.py` - 传递 `sandbox_mode` 到 WebAnalyzer
- `metadata.yaml` - 版本升级至 v1.6.2

---

### [v1.6.1] - 2026-04-21

#### Bug修复

- **修复 httpx 代理参数废弃导致的 TypeError** (`core/analyzer`)
  - `httpx>=0.24.0` 中 `proxies` (dict) 参数已废弃，改为 `proxy` (str) 参数
  - 修复用户配置代理后因 API 不兼容导致请求失败的问题

#### 功能增强

- **新增智能截图等待策略** (`core/analyzer`, `_conf_schema.json`)
  - 新增 `screenshot_wait_strategy` 配置项，支持三种等待策略：
    - `fixed`：固定等待时间（默认，保持原有行为）
    - `networkidle`：等待网络空闲后再截图，适应不同页面加载速度
    - `smart`：先等待网络空闲（上限 5s），再附加 500ms 缓冲（推荐）
  - 截图重试路径同样支持等待策略，确保一致性

#### 文件修改

- `core/analyzer.py` - 修复代理参数、实现智能等待策略逻辑
- `core/config_loader.py` - 加载 `screenshot_wait_strategy` 配置
- `core/message_handler.py` - 传递等待策略到截图方法
- `main.py` - 传递新配置到 MessageHandler
- `_conf_schema.json` - 新增 `screenshot_wait_strategy` 配置项
- `metadata.yaml` - 版本升级至 v1.6.1

---

### [v1.6.0] - 2026-04-19

#### Bug修复

- **修复 Playwright 浏览器路径检测缺失** (`core/analyzer`)
  - `_check_browser_installed_async` 的 `possible_exec_paths` 补充 `chrome-linux64/chrome` 和 `chrome-headless-shell-linux64/chrome-headless-shell` 路径
  - 新版 Playwright 使用 `chrome-linux64` 替代旧版 `chrome-linux`，安装后检测会因路径不匹配而返回 False
  - `common_paths` 列表同步补充 `chrome-linux64` 变体路径

- **修复 `PLAYWRIGHT_BROWSERS_PATH` 环境变量设置时序错误** (`core/analyzer`)
  - 将环境变量设置从 `async_playwright().start()` 之后移到之前
  - Playwright 在初始化时即确定浏览器搜索路径，后续设置环境变量无效

- **修复持久化路径误判目录为可执行文件** (`core/analyzer`)
  - `_ensure_browser_installed` 中使用 `os.path.isfile()` 替代 `os.path.exists()`
  - 防止目录路径（如 `playwright_browsers/`）被当作浏览器可执行文件路径，触发 EACCES 错误
  - 安装后检测失败时不再保存目录路径到安装状态，仅在确认找到可执行文件时才标记 `installed: True`

- **新增 Linux 环境浏览器系统依赖自动安装** (`core/analyzer`)
  - 浏览器二进制安装成功后，在 Linux 环境下自动运行 `playwright install-deps chromium`
  - 解决 Docker 环境缺少 `libnspr4.so` 等系统依赖库导致浏览器启动失败的问题
  - 依赖安装失败不阻断主流程，仅记录警告日志

#### 文件修改

- `core/analyzer.py` - 修复路径检测、环境变量时序、持久化路径校验、新增系统依赖安装
- `metadata.yaml` - 版本升级至 v1.6.0

---

### [v1.5.9] - 2026-04-16

#### Bug修复

- **修复 httpx.Limits 参数错误导致 TypeError 崩溃** (`core/analyzer`)
  - `httpx.Limits` 不支持 `max_response_size` 参数，移除该无效参数
  - 改为在 `_fetch_with_retry` 中通过 `Content-Length` 响应头检查响应大小（10MB 限制），防止超大响应导致 OOM

- **修复新版平台适配器消息发送兼容性** (`core/plugin_helpers`)
  - 优先使用 `bot.send_group_msg`/`bot.send_private_msg` 发送消息以获取 `message_id`（支持自动撤回）
  - 使用 `hasattr` 检查 bot API 可用性，不可用时自动回退到 `event.send()`
  - 移除 `send_result` 死代码，修正 `user_id` 为空时的日志显示

#### 文件修改

- `core/analyzer.py` - 移除无效 httpx.Limits 参数，添加 Content-Length 响应大小检查
- `core/plugin_helpers.py` - 优化 QQ 平台消息发送逻辑，优先使用 bot API 支持撤回，添加回退机制
- `metadata.yaml` - 版本升级至 v1.5.9

---

### [v1.5.8] - 2026-04-14

#### 安全修复

- **修复 SSRF 漏洞** (`core/analyzer`, `core/utils.py`)
  - 限制 URL 协议仅为 http/https，阻止其他协议（如 file、ftp 等）
  - 新增私有/回环 IP 地址检测，使用 `ipaddress` 模块阻止对内网地址的访问
  - 影响文件：`core/analyzer.py`、`core/utils.py`、`main.py`

- **限制 HTTP 响应体大小** (`core/analyzer`)
  - 限制 httpx 客户端最大响应体为 10MB，防止超大响应导致内存溢出
  - 结合 `max_content_length` 配置实现双层防护

- **代理配置日志脱敏** (`core/config_loader`)
  - 代理配置校验日志中对 URL 认证信息进行脱敏处理，防止凭据泄露

- **修复字符串格式化注入** (`core/command_handlers`, `core/llm_analyzer`, `core/config_loader`, `core/utils.py`)
  - 对用户可控内容进行花括号转义，防止 `str.format()` 异常和信息注入
  - 影响文件：`command_handlers.py`、`llm_analyzer.py`、`config_loader.py`、`utils.py`

- **缓存文件命名升级** (`core/cache`)
  - 缓存文件哈希算法从 MD5 升级为 SHA-256，提升安全性

#### 重构

- **截图配置结构重构** (`core/config_loader`)
  - 将独立的 `screenshot_width` 和 `screenshot_height` 配置合并为嵌套的 `截图尺寸` 对象
  - 更新配置兼容性映射以支持新的嵌套结构
  - 保持默认值（1280x720）和向后兼容性

#### Bug修复

- **优化浏览器池事件循环处理** (`core/analyzer`)
  - 使用 `asyncio.get_running_loop()` 替代 `asyncio.get_event_loop()`，避免弃用警告

- **移除潜在异步冲突** (`core/screenshot_temp_manager`)
  - 移除 ScreenshotTempManager 中的自动清理任务启动，避免潜在的异步冲突

#### 文件修改

- `core/analyzer.py` - SSRF 防护、响应大小限制、浏览器池优化
- `core/cache.py` - 缓存哈希算法升级
- `core/command_handlers.py` - 字符串格式化安全
- `core/config_loader.py` - 截图配置重构、代理日志脱敏
- `core/llm_analyzer.py` - 字符串格式化安全
- `core/screenshot_temp_manager.py` - 移除潜在异步冲突
- `core/utils.py` - URL 验证安全增强、字符串格式化安全
- `main.py` - SSRF 防护集成

---

### [v1.5.7] - 2026-04-12

#### 功能增强

- **新增网页抓取模式配置** (`core/analyzer`, `_conf_schema.json`)
  - 新增 `fetch_mode` 配置项，支持 `httpx`（默认）和 `playwright` 两种网页抓取模式
  - Playwright 模式通过浏览器渲染获取网页内容，支持 JS 动态加载的页面
  - Playwright 抓取失败时自动回退到 httpx 模式，确保可靠性
  - 完善浏览器路径配置和重试逻辑

- **新增 LLMTOOL 模式多 URL 处理策略** (`main.py`, `_conf_schema.json`)
  - 新增 `llmtool_url_strategy` 配置项，支持三种策略：
    - `auto_analyze`（默认）：自动分析所有检测到的 URL
    - `llm_hint`：在消息中注入提示，引导 LLM 逐个分析
    - `batch_tool`：注册批量分析工具供 LLM 自主调用
  - 新增 `analyze_batch_urls_tool` LLM 工具方法，支持批量 URL 分析

#### Bug修复

- **优化浏览器实例回收异常处理** (`core/analyzer`)
  - 为浏览器实例回收操作添加异常捕获，避免因回收失败导致程序中断

- **增强策略配置校验** (`main.py`)
  - 为 `llmtool_url_strategy` 配置项增加有效性校验，无效时自动回退至默认值 `auto_analyze`
  - 移除冗余的兜底日志逻辑，简化策略分支代码
  - 在错误处理结果中补充 `has_screenshot` 字段，确保返回数据结构一致性

#### 其他

- 更新 LICENSE 版权信息

---

### [v1.5.6] - 2026-04-01

#### 功能增强

- **新增系统浏览器自动检测** (`core/analyzer`)
  - 启动时优先检测系统已安装的 Chromium 内核浏览器（Chrome > Edge > Chromium），找到即直接使用，无需下载 Playwright 自带浏览器
  - 支持 Windows 和 Linux 常见安装路径
  - 自动获取并展示检测到的浏览器版本信息
  - `browser_install_status.json` 中 `browser_type` 字段现记录实际使用的浏览器名称

---

### [v1.5.5] - 2026-04-01

#### 功能增强
- **新增LLM事件传播控制** (`main.py`, `core/config_loader`, `_conf_schema.json`)
  - 新增 `allow_llm_propagation` 配置项（消息管理 → 事件传播，默认开启）
  - 启用后，插件自动分析完URL不会阻止消息继续传递给LLM，用户会同时收到分析结果和LLM回复
  - 修复自动分析模式下事件被拦截导致LLM无法收到原始消息的问题

---

### [v1.5.4] - 2026-03-29

#### 功能增强
- **新增截图隐藏IP功能** (`core/analyzer`, `main.py`, `core/config_loader`)
  - 新增 `hide_ip` 配置项，启用后截图浏览器将通过代理访问目标网页
  - 代理配置同时应用于 Playwright 浏览器实例（此前仅应用于 httpx 抓取请求）
  - 双层 WebRTC 屏蔽机制：Chromium 启动参数 + 页面级 JS 注入，防止通过 WebRTC 泄漏真实 IP
  - 错误回退浏览器启动同样支持 IP 隐藏配置，确保一致性

#### 配置调整
- 新增 `hide_ip` 配置项（网络设置分类，默认关闭），需配合代理使用

---

### [v1.5.3] - 2026-03-23

#### Bug修复
- **优化浏览器路径检测与启动逻辑** (`core/analyzer`)
  - 新增 `_detected_browser_path` 属性存储检测到的浏览器可执行文件路径
  - 从持久化记录恢复浏览器路径时，增加路径存在性校验
  - 安装浏览器后重新检测可执行文件确切路径并保存
  - 启动浏览器时优先使用检测到的路径，否则回退到环境变量方式
  - 优化日志输出，明确显示浏览器路径状态

#### 技术改进
- **增强多平台消息发送与撤回兼容性** (`core/plugin_helpers`)
  - 新增 Telegram 平台支持，通过 `client` 属性处理消息发送与撤回
  - 优化平台识别逻辑，使用 `get_platform_name()` 区分 QQ 和 Telegram
  - 改进消息发送流程，支持 topic 群组的 `chat_id` 处理（去除 `thread_id`）
  - 增强撤回任务闭包，确保变量正确捕获并支持多平台撤回操作
  - 更新日志输出，更清晰地反映平台信息和发送状态

---

### [v1.5.2] - 2026-03-05

#### Bug修复
- **修复路径拼接错误** - 解决 `unsupported operand type(s) for /: 'str' and 'str'` 错误
  - 在所有路径拼接操作前确保使用 `Path()` 包装字符串
  - 修复 `core/analyzer.py` 中的 `_get_browser_install_path()` 和浏览器状态文件路径初始化
  - 添加类型检查和详细的调试日志

- **修复浏览器安装判断逻辑** - 解决返回码 250 导致的误判问题
  - 智能判断安装成功：检查文件下载成功标记而非仅依赖返回码
  - 忽略非关键的 DeprecationWarning（如 Node.js 的 url.parse 警告）
  - 验证浏览器可执行文件是否真实存在
  - 增强日志记录，提供详细的安装状态信息

---

### [v1.5.1] - 2026-02-23

#### 性能优化
- **浏览器安装流程异步化** - 将浏览器安装流程改为完全异步，避免阻塞框架和其他模块的运行
- **新增安装进程锁机制** - 实现类级别锁 `_browser_install_lock`，防止并发安装导致的资源冲突
- **新增安装状态持久化** - 实现浏览器安装状态的持久化存储，避免重复检查，提升启动速度
- **优化安装路径管理** - 浏览器安装到安全路径（`data/plugin_data/astrbot_plugin_web_analyzer/playwright_browsers/`），避免被系统清理

#### 技术改进
- **新增异步检查方法** - `_check_browser_installed_async()` 使用 Playwright 异步 API 检查浏览器
- **新增异步安装方法** - `_install_browser_async()` 使用 `asyncio.create_subprocess_exec` 异步安装浏览器
- **新增持久化方法** - `_load_install_status()` 和 `_save_install_status()` 管理安装状态
- **新增路径管理方法** - `_get_browser_install_path()` 获取安全的安装路径
- **双重检查锁定模式** - 确保多实例场景下只安装一次浏览器
- **智能等待机制** - 当其他实例正在安装时，当前实例会等待完成而不是重复安装

#### 文件修改
- **core/analyzer.py** - 新增 5 个方法，重构 `_ensure_browser_installed()` 方法，新增 3 个类属性

#### 说明
- 此优化大幅提升了插件启动速度，首次检查后持久化安装状态，后续启动无需重复检查
- 完全异步化确保不阻塞框架运行，提升整体性能
- 安装锁机制保证了并发安全性
- 实际运行验证：后续请求直接使用持久化记录，快速启动

---

### [v1.5.0] - 2026-02-22

#### Bug修复
- **修复所有core模块导入失败问题** - 解决 `ModuleNotFoundError: No module named 'core.cache'` 及相关错误
- **统一采用相对导入** - 将 `core/` 目录下所有模块的绝对导入改为相对导入（`.`），避免与 AstrBot 框架自身的 `core` 目录冲突
- **修复的文件**:
  - `core/config_loader.py` - 修复3处导入
  - `core/plugin_helpers.py` - 修复4处导入
  - `core/message_handler.py` - 修复6处导入
  - `core/error_handler.py` - 修复1处导入
  - `core/command_handlers.py` - 修复1处导入

#### 技术改进
- **标准化导入方式** - 所有模块间导入统一使用相对导入（`from .module import Class`），这是 Python 包内部模块互相导入的标准做法
- **提高兼容性** - 确保插件在 AstrBot 框架中能够正常加载和运行
- **优化代码结构** - 移除不必要的 `sys.path` 设置代码，简化导入逻辑

#### 说明
- 此修复解决了插件启动时的导入错误
- 现在插件应该能够正常加载和运行
- 请重新启动 AstrBot 以应用此修复

---

### [v1.4.9] - 2026-02-09

#### Bug修复
- **修复模块导入失败问题** - 解决 `ModuleNotFoundError: No module named 'core.analyzer'` 错误
- **采用相对导入** - 将 `main.py` 中的绝对导入改为相对导入（`.core`），避免与 AstrBot 框架自身的 `core` 目录冲突
- **移除冗余代码** - 清理不再需要的 `sys.path` 设置代码，简化导入逻辑

---

### [v1.4.8] - 2026-02-06

#### 性能优化
- **优化screenshot_only模式** - 当启用screenshot_only模式时，跳过网页抓取和LLM分析，直接生成截图，大幅提升响应速度
- **新增快速路径** - 在process_single_url方法中添加screenshot_only快速通道，避免不必要的操作
- **独立缓存键** - screenshot_only模式使用独立的缓存键，避免与完整分析模式缓存冲突

#### 功能改进
- **跳过冗余操作** - screenshot_only模式不再执行以下耗时操作：
  - 网页HTML抓取 (fetch_webpage)
  - 内容结构化提取 (extract_content)
  - LLM智能分析 (analyze_with_llm)
  - 特定内容提取 (extract_specific_content)
- **直接截图** - 只调用capture_screenshot生成网页截图

#### 资源节省
- **减少网络请求** - 不抓取网页HTML内容
- **节省内存占用** - 不存储网页内容和分析结果
- **降低LLM消耗** - 不调用LLM进行分析，节省token消耗
- **减少计算开销** - 不进行内容提取和处理

#### 代码质量提升
- **新增_process_screenshot_only方法** - 专门处理screenshot_only模式的URL
- **新增_generate_screenshot_for_only_mode方法** - 为screenshot_only模式生成截图
- **优化缓存策略** - 使用{url}_screenshot_only作为独立缓存键

---

### [v1.4.7] - 2026-02-03

#### Bug修复
- **修复screenshot_only模式** - screenshot_only模式现在直接发送截图，完全绕过合并转发逻辑
- **修复both模式** - both模式下合并转发只包含文字，截图独立发送
- **修复analysis_only模式** - analysis_only模式下正确只发送文字，不发送截图
- **修复LLMAnalyzer.llm_enabled属性缺失** - 添加llm_enabled属性到LLMAnalyzer类
- **修复analyze_with_llm方法参数** - 修正方法参数顺序和类型注解
- **修复web_mode配置保存** - 添加配置保存逻辑，确保模式切换持久化
- **恢复analyze_webpage_with_decision_tool方法** - 恢复LLM自主决策工具方法

#### 代码质量提升
- **添加_send_screenshots_only方法** - 专门处理screenshot_only模式的发送逻辑
- **优化截图发送逻辑** - 明确不同模式下的截图发送行为
- **完善错误处理** - 改进异常处理和日志记录

---

### [v1.4.6] - 2026-02-03

#### 功能增强
- **新增截图临时文件管理器** - 实现专用的 `ScreenshotTempManager` 模块，使用 TTL 机制管理截图临时文件的生命周期
- **LRU 缓存策略** - 截图内存缓存采用 LRU（最近最少使用）算法，自动管理缓存容量
- **后台自动清理** - 新增后台任务自动清理过期的临时文件，优化磁盘空间使用
- **并发控制机制** - 添加信号量控制截图和消息处理的并发数量，避免资源耗尽
- **批量截图准备** - 支持批量准备截图临时文件路径，提高多链接处理效率

#### 代码质量提升
- **模块职责分离** - 将截图临时文件管理逻辑从 `MessageHandler` 中分离到独立的 `ScreenshotTempManager` 类
- **配置加载器重构** - 优化 `core/config_loader.py` 的代码结构和格式
- **配置架构更新** - 重新组织 `_conf_schema.json` 配置结构，提高可读性和可维护性
- **代码注释完善** - 为新增功能添加详细的文档字符串和注释

#### Bug修复
- **临时文件清理优化** - 修复临时文件可能过早被删除的问题，确保文件在使用期间不被误删
- **并发安全改进** - 通过 TTL 机制避免并发场景下的文件访问冲突
- **缓存数据一致性** - 优化内存缓存和文件缓存的同步机制

#### 性能优化
- **内存使用优化** - LRU 缓存自动清理最久未使用的截图，避免内存占用过高
- **I/O 性能提升** - 优先使用内存缓存，减少磁盘 I/O 操作
- **并发处理优化** - 通过信号量控制并发数量，避免系统资源过载

---

### [v1.4.5] - 2026-02-02

#### Bug修复
- **修复合并转发功能**
- **缓存路径修复** - 修复缓存目录路径错误
- **配置加载修复** - 支持新旧两种配置格式自动转换
- **缓存数据处理修复** - 修复缓存中截图数据的加载和处理逻辑
- **临时文件路径修复** - 避免文件过早删除
- **截图判断逻辑优化** - 提高代码可读性和稳定性

---

## [v1.4.4] - 2026-02-02

### 重大重构 - 模块化架构升级

#### 代码结构优化
- **核心模块化** - 将 `main.py` 拆分为多个专职模块，遵循 PEP 8 规范：
  - `core/constants.py` - 错误类型常量定义
  - `core/config_loader.py` - 配置加载和验证
  - `core/error_handler.py` - 统一错误处理
  - `core/result_formatter.py` - 结果格式化
  - `core/llm_analyzer.py` - LLM 分析逻辑
  - `core/message_handler.py` - 消息处理和发送

#### 功能完整性
- **保留所有原有功能** - 所有功能均已完整实现并测试
- **智能撤回修复** - 修复智能撤回功能，支持智能撤回和定时撤回两种模式
- **配置加载优化** - 重构配置加载流程，使用 `ConfigLoader` 统一管理
- **错误处理增强** - 实现分级错误处理，提供详细的错误信息
- **组件初始化优化** - 改进初始化顺序，避免属性访问错误

#### 代码质量提升
- **单一职责原则** - 每个模块专注于单一职责
- **降低循环复杂度** - 将复杂方法拆分为多个简单方法
- **提高可维护性** - 代码结构更清晰，逻辑更容易理解
- **增强可扩展性** - 模块化设计便于后续功能扩展
- **完善文档** - 添加详细的文档字符串和注释

#### 向后兼容
- **配置兼容** - 配置文件结构保持不变
- **API 兼容** - 所有命令和功能正常工作
- **接口兼容** - 插件接口保持兼容

#### 新增文档
- **REFACTORING.md** - 详细的重构文档，说明重构内容和改进

---

## [v1.4.3] - 2026-01-24

### Bug修复
- 修复PNG格式截图失败问题：Playwright的`quality`参数仅适用于JPEG格式，不适用于PNG格式
- 优化截图参数传递逻辑，根据截图格式动态决定是否传递`quality`参数
- 符合Playwright官方规范，避免版本兼容性问题
- 更新截图方法文档字符串，明确说明`quality`参数仅适用于JPEG和WebP格式

## [v1.4.2] - 2026-01-14

### 代码质量提升与重构

#### 代码结构优化
- **analyzer.py重构** - 降低循环复杂度:
  - 将`capture_screenshot`方法(200+行)拆分为7个专职方法
  - 拆分`fetch_webpage`方法,提取HTTP请求头构造和重试逻辑
  - 拆分`extract_content`方法,提取内容选择器和提取逻辑
  - 提高代码可测试性和可维护性

- **cache.py重构** - 提高可读性:
  - 拆分`__init__`方法为多个辅助方法
  - 优化`get`和`set`方法,提取缓存检查和数据创建逻辑
  - 增强代码结构和逻辑清晰度

- **utils.py重构** - 增强注释和示例:
  - 为所有公共方法添加详细文档字符串
  - 添加实际使用示例
  - 拆分`is_domain_allowed`方法,提取域名检查逻辑

#### 具体优化内容
1. **单一职责原则(SRP)**: 每个方法只负责一个明确的任务
2. **降低循环复杂度**: 将复杂方法拆分为多个简单方法
3. **提高可维护性**: 代码结构更清晰,逻辑更容易理解
4. **增强注释**: 添加370+行注释和使用示例
5. **改进错误处理**: 错误处理逻辑更加清晰和健壮

### 代码质量改进
- 代码结构更清晰,更易于维护

## [v1.4.1] - 2026-01-08

### Bug修复
- 修复合并转发消息发送失败问题：解决因消息过长导致的retcode=1200错误
- 实现主动消息大小检查机制，超过10000字符时自动降级为普通消息发送
- 添加双重保障机制：主动大小检查 + 异常捕获，确保消息能正常送达
- 优化降级发送逻辑，统一处理分析结果和截图发送

## [v1.4.0] - 2026-01-07

### 功能增强
- 增强内容提取功能：支持提取视频、音频、引用、标题、段落、按钮和表单等多种内容类型
- 扩展`extract_specific_content`方法，实现对各类内容的详细提取逻辑
- 优化图片提取，包含alt文本信息
- 新增自定义模板支持：允许用户通过配置自定义分析结果的输出格式
- 实现`_load_template_settings`方法加载模板配置
- 新增`_render_custom_template`方法，支持变量替换的模板渲染
- 增强`_apply_result_settings`方法，支持应用自定义模板

### 配置调整
- 在`_conf_schema.json`中添加`template_settings`配置项
- 支持启用/禁用自定义模板
- 支持配置模板内容和格式
- 更新`validate_extract_types`方法，支持验证新增的内容类型

## [v1.3.9] - 2026-01-07

### Bug修复
- 修复Telegram平台事件处理错误：解决'TelegramPlatformEvent' object has no attribute 'bot'问题，使插件能够兼容不同类型的事件对象
- 优化_send_processing_message方法，添加bot属性检查，确保在没有bot实例时仍能正常发送消息
- 修复特定内容提取不工作的问题：将analysis_result += specific_content_str代码的缩进调整到元信息处理条件判断的外部，确保无论网页是否包含元信息，都会将提取到的特定内容添加到分析结果中
- 修复依赖缺失问题：在requirements.txt中添加pyee>=11.0.0依赖，解决部分环境网页截图功能中可能出现的"No module named 'pyee.asyncio'"错误

## [v1.3.8] - 2026-01-05

### 代码质量提升与重构
- 重构`_get_error_type`函数：将大量if-elif条件判断改为规则列表，降低循环复杂度，拆分为8个更小的方法，每个方法专注于单一职责
- 重构`detect_content_type`函数：使用内容类型规则列表替代重复的if-elif判断，提高可维护性，拆分为2个更小的方法，分离规则定义和匹配逻辑
- 重构`_handle_error`函数：使用字典映射简化日志记录，优化错误信息生成逻辑，拆分为3个更小的方法，优化错误处理流程
- 重构`_get_param_hints`函数：拆分为4个更小的方法，提高命令提示功能可维护性
- 重构`_load_analysis_settings`函数：优化配置加载逻辑，简化函数结构，拆分为7个更小的方法，每个方法负责一类配置
- 重构`_get_available_commands`函数：拆分为8个更小的方法，每个方法返回一个命令的信息
- 重构`get_url_priority`函数：拆分为`_is_news_domain`、`_is_tech_domain`和`_is_video_domain`三个辅助函数，分离路径和域名优先级计算
- 重构`extract_urls`函数：拆分为5个更小的方法，分离URL提取的不同阶段
- 重构`normalize_url`函数：拆分为2个更小的方法，简化URL规范化逻辑
- 重构`_get_content_type_rules`函数：将返回类型从元组列表改为字典，简化函数结构
- 拆分`_preload_cache`函数：将其拆分为多个辅助函数，每个函数只负责一个具体任务
- 拆分`_release_memory`函数：将浏览器实例池优化提取为独立的异步函数
- 拆分`_cleanup`函数：拆分为`_clean_expired_cache`和`_cleanup_lru_cache`两个辅助函数
- 简化`_save_cache_to_disk`函数：提取截图处理逻辑到单独的`_process_screenshot_for_cache`函数
- 优化`_load_network_settings`函数：拆分为`_load_basic_network_settings`、`_load_concurrency_settings`、`_load_priority_settings`、`_load_url_processing_settings`和`_validate_proxy`五个辅助函数
- 修复代码质量问题：移除未使用的变量和导入，使用ruff --fix修复部分格式化问题
- 使用ruff格式化所有代码，确保代码符合PEP 8规范
- 提高代码的可读性和可维护性

## [v1.3.7] - 2026-01-04

### Bug修复
- 修复LLM工具调用失败问题：完善工具方法文档字符串，确保@filter.llm_tool装饰器能正确生成参数定义
- 修复analyze_webpage_tool函数参数解析问题，添加详细的Args文档
- 修复analyze_webpage_with_decision_tool函数参数解析问题，添加详细的Args文档

## [v1.3.6] - 2026-01-03

### 功能增强
- 浏览器实例池管理优化：实现高效的浏览器实例复用机制，增加定期清理任务，限制最大实例数量
- 内存监控机制改进：延长检查间隔至5分钟，优化内存释放策略，增强容错机制
- 缓存策略优化：实现LRU缓存，添加内容哈希到URL的映射，优化缓存清理机制
- 错误处理机制增强：完善错误类型枚举，增强处理逻辑，改进日志记录
- LLM提示词改进：为娱乐资讯、体育新闻、教育资讯等新内容类型添加详细模板
- 内容类型检测算法改进：支持更多内容类型，提高检测准确性
- 域名统一处理功能：修复google.com和www.google.com等域名变体的重复分析问题，实现可自定义的域名统一处理

### 性能优化
- 优化并发处理机制，支持动态调整并发数
- 改进URL处理优先级评估，确保重要URL优先处理
- 增强批量URL处理效率，支持分批次处理

### 代码质量提升
- 代码结构优化：将复杂方法拆分为多个独立功能的小方法，重构_process_single_url方法
- 代码风格统一：使用ruff工具检查和修复422个代码风格问题，确保代码符合PEP 8规范
- 完善代码注释，增强代码的可理解性

### 配置调整
- 浏览器实例池配置：设置最大实例数量为3，清理间隔为5分钟，实例超时时间为30分钟
- 内存检查间隔从60秒延长到5分钟，降低性能开销
- 实现基于内存使用情况的动态浏览器实例数量调整
- 新增enable_unified_domain配置项，支持自定义是否启用域名统一处理功能
- 在_conf_schema.json中添加enable_unified_domain配置，支持通过AstrBot管理面板进行配置

## [v1.3.5] - 2025-12-27

### 功能增强
- 新增LLM自主决策功能，允许LLM决定返回分析结果还是截图
- 实现`analyze_webpage_with_decision`函数工具，支持指定返回内容类型
- 支持三种返回类型：`analysis_only`（仅分析结果）、`screenshot_only`（仅截图）、`both`（两者都返回）

### 配置调整
- 新增`enable_llm_decision`配置项，用于控制是否启用LLM自主决策功能
- 将`enable_llm_decision`配置项添加到`analysis_settings`中，使其与分析相关配置更集中

## [v1.3.4] - 2025-12-26

### 功能增强
- 新增LLM Tool模式，将其合并到analysis_mode配置中
- 当analysis_mode设置为LLMTOOL时，不自动分析链接，让LLM自己决定是否调用analyze_webpage工具
- 当analysis_mode为其他值时，使用对应模式的解析方式
- 注册analyze_webpage工具，供LLM自行调用
- 支持自动补全URL协议头，处理没有协议头的URL（如www.google.com）
- 支持URL预处理，去除可能的反引号、空格等
- 支持URL规范化，确保URL格式一致
- 新增详细的日志记录，便于调试和监控
- 当未启用LLMTOOL模式时，拒绝analyze_webpage工具调用

### 配置调整
- 将LLM Tool模式合并到analysis_mode配置中，新增LLMTOOL选项
- 移除llm_tool_settings配置项和enable_llm_tool配置开关
- 分析模式现在包含四个选项：auto(自动)、manual(手动)、hybrid(混合)、LLMTOOL(LLM智能决定)
- 当analysis_mode为LLMTOOL时，不自动分析链接，让LLM自己决定

## [v1.3.3] - 2025-12-25

### 功能增强
- 新增分析模式功能，支持自动分析、手动分析和混合模式三种模式
- 新增 analysis_mode 配置项，可在配置中选择分析模式
- 新增 /web_mode 管理员命令，支持动态切换分析模式
- 支持命令别名：/分析模式、/网页分析模式
- 在 manual 模式下，必须使用 /网页分析 命令才会分析链接
- 在 auto 模式下，自动检测并分析消息中的链接
- 在 hybrid 模式下，默认自动分析，管理员可通过命令临时切换
- 优化 auto_detect_urls 方法，支持根据分析模式控制自动分析行为
- 更新 /web_config 命令，显示当前分析模式

### 配置调整
- 新增 analysis_mode 配置项，支持 auto、manual、hybrid 三种模式
- auto_analyze 配置项标记为已废弃，建议使用 analysis_mode 配置
- 保持向后兼容，支持旧的 auto_analyze 配置项

## [v1.3.2] - 2025-12-23

### Bug修复
- 修复无协议头URL识别时重复匹配的问题，当消息中包含带协议头的URL时，避免将URL中的域名部分再次识别为无协议头URL

## [v1.3.1] - 2025-12-23

### 功能增强
- 新增无协议头URL识别功能，支持识别不包含协议头的URL（如 www.example.com 或 example.com）
- 新增 enable_no_protocol_url 配置项，可控制是否启用无协议头URL识别
- 新增 default_protocol 配置项，可设置无协议头URL使用的默认协议（http或https）

### Bug修复
- 改进无协议头URL正则表达式，要求域名每部分至少2个字符，避免匹配无效域名（如 cn.nd）
- 优化分析结果发送逻辑，当所有URL都分析失败时不发送消息，避免发送错误提示

## [v1.3.0] - 2025-12-22

### 功能增强
- 实现智能撤回功能，将原有的定时撤回升级为支持智能撤回
- 智能撤回模式下，分析完成后立即撤回处理中消息，提升用户体验
- 支持配置撤回类型：time_based(定时撤回)或smart(智能撤回)
- 新增smart_recall_enabled配置项，可独立控制是否启用智能撤回

### 配置调整
- 新增recall_type配置项，支持选择撤回类型
- 新增smart_recall_enabled配置项，控制智能撤回功能
- 默认撤回类型设为智能撤回

## [v1.2.9] - 2025-12-21

### Bug修复
- 修复浏览器实例池管理问题，当浏览器实例无效时自动创建新实例
- 解决 `Browser.new_page: Target page, context or browser has been closed` 错误
- 提高截图功能的稳定性和可靠性

## [v1.2.8] - 2025-12-15

### 功能增强
- 增强LLM分析能力，新增多种分析模板，支持智能模板选择
- 完善错误处理机制，实现错误分级和分类
- 优化截图功能，支持截图裁剪
- 改进缓存机制，新增基于内容哈希的缓存策略和缓存预加载
- 优化并发处理，实现基于优先级的任务调度和动态并发控制
- 增强资源管理，新增内存监控和自动释放机制
- 优化结果展示，新增多种结果展示模板和结果折叠功能
- 改进命令系统，支持命令补全和参数提示功能

### 代码重构
- 重构代码结构，优化依赖关系，统一代码风格
- 重构配置加载流程，确保所有属性在使用前被正确初始化
- 优化组件初始化顺序，避免属性访问错误
- 清理冗余代码，移除未使用的依赖和功能

### 文档更新
- 更新 README.md
- 同步配置文档与代码实现
- 编写详细使用手册，新增配置指南和常见问题解答

## [v1.2.7] - 2025-12-14

### 功能增强
- 新增自动撤回正在分析提醒消息功能，提升用户体验
- 添加 `recall_settings` 配置项，支持控制是否启用自动撤回及撤回延迟时间

## [v1.2.6] - 2025-12-13

### 权限控制
- 将缓存管理指令（`web_cache`、`网页缓存`、`清理缓存`）改为仅管理员可用

## [v1.2.5] - 2025-12-12

### 性能优化
- `main.py` 中 `_extract_specific_content` 方法避免重复创建 `WebAnalyzer` 实例
- `analyzer.py` 中 `capture_screenshot` 方法添加浏览器安装检查缓存，避免每次截图都执行安装命令
- 所有URL在使用前进行规范化处理，提高缓存清理效率，避免重复分析
- 在分析网页前对URL进行去重处理，减少重复分析，提高响应速度

### Bug修复
- `main.py` 中 `export_analysis_result` 方法修复不存在的 `self.cache` 属性引用
- `cache.py` 中移除两个未使用的 `has_screenshot` 变量
- `analyzer.py` 中修复网页解析时 `'NoneType' object is not callable` 错误
- 修复BeautifulSoup API使用错误：移除`element.copy()`调用，直接处理原始元素，提高解析健壮性

### 代码质量提升
- `cache.py` 中 `__init__` 方法确保 `cache_dir` 参数正确初始化

### � 功能优化
- 新增 `normalize_url` 方法，统一处理URL格式，解决缓存清理后仍使用缓存的问题
- `analyzer.py` 中 `fetch_webpage` 方法添加完整浏览器请求头，解决403 Forbidden问题

## [v1.2.4] - 2025-12-07

### 功能优化
- 合并转发功能优化：支持群聊和私聊单独设置
- 合并转发包含截图：新增 `include_screenshot` 配置选项，支持将截图合并到转发消息中
- 发送内容类型自定义：新增 `send_content_type` 配置选项，允许选择发送分析结果、截图或两者都发送

### 配置调整
- 将 `merge_forward_enabled` 改为对象类型，新增 `group` 和 `private` 子配置
- 将所有配置项重新分组为9个类别，包括网络设置、域名管理、分析设置等，使配置结构更清晰

## [v1.0.0 - v1.2.3] - 2025-12-05

### 功能特性
- 自动识别URL功能
- 智能内容提取
- LLM智能分析
- 网页截图功能
- 异步并发处理
- 高度可配置选项
- 域名控制
- 多平台支持
- 内容统计
- 多链接处理
- 网页翻译
- 结果缓存
- 特定内容提取
- 缓存管理
- 分析结果导出
- 代理支持
- 请求重试机制
- 配置验证
- 支持合并转发功能
- 新增了多种命令别名
- 支持自定义截图格式和尺寸
