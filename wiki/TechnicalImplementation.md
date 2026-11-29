# 技术实现

## 模块结构

```
main.py                     插件入口：命令、助手工具、交付、只读面板 API
core/
  browser.py                CDP 驱动（进程、临时配置、协议多路复用）
  screenshot.py             截图服务：实例池、截图/渲染、诊断、内存监控
  capture_pipeline.py       共用截图流水线：校验 → 缓存 → 截图 → 裁剪
  content_fetcher.py        正文抓取：httpx 流式 / 浏览器渲染
  cache.py                  截图缓存：URL+参数键、内存 LRU + 磁盘
  urls.py                   链接提取、校验、规范化、域名规则
  config_loader.py          配置读取与 v1.x 迁移
  messaging.py              提示消息发送与撤回
  error_handler.py          错误归类与用户可读提示
  constants.py              错误类型与文案
views/
  dashboard/                管理面板（plugin_page）
  screenshot_card/          ChatUI 截图结果卡片（chat_message）
.astrbot-plugin/i18n/       面板与卡片的多语言资源
```

## 截图流水线

自动识别与 `/网页截图` 从消息中提取链接；`capture_webpage` 工具直接接收完整 URL。三者共用同一条截图流水线：

1. **访问规则**：校验 URL 和实际主机，黑名单优先，其次允许列表；默认拦截非公网字面 IP 与 `localhost`；
2. **批内去重**：保留消息或参数顺序；开启 `www` 合并时保留第一个获准的地址，不改写主机；
3. **缓存查询**：键 = SHA-256(实际请求 URL + 截图参数)；不同主机、不同路径分别缓存；
4. **截图**：从实例池借出浏览器 → 新建隔离标签页 → 导航 → 按策略等待 → 截图 → 读取 `document.title` 与 `location.href` → 归还实例；
5. **裁剪与缩略图**：按配置裁剪；生成 480px JPEG 缩略图供卡片使用；
6. **写缓存**：JSON 元数据 + 截图二进制同目录存放。

只有实例自身故障（如意外断连或进程退出）才会更换实例重试。页面加载失败、截图响应超出 DevTools 传输上限（64 MiB，包含 Base64 数据）或截图命令超时，都不会重复截图。每次操作独占借出的实例，传输超限只会关闭该次操作使用的连接。

## 链接识别与校验

| 方案 | 调研结论 |
| --- | --- |
| [CommonMark](https://spec.commonmark.org/current/#autolinks) / [GFM Autolinks](https://github.github.io/gfm/#autolinks-extension) | 用于参考尖括号引用、句末标点和括号规则。GFM 的总量平衡规则不能区分 `/a)/Foo_(bar)` 中位置不同的两个右括号；插件按位置配对，只移除末尾未配对的闭合符号。插件不渲染或完整解析 Markdown。 |
| [`linkify-it-py` 2.2.0](https://pypi.org/project/linkify-it-py/2.2.0/) | 能离线识别 `x.com?x=1#view`，但实测会把 `/a)/Foo_(bar)` 截成 `/a`，漏掉紧跟中文的 `看https://…` 与方括号 IPv6。没有引入该依赖。 |
| [`urllib.parse`](https://docs.python.org/3/library/urllib.parse.html#url-parsing-security) / [HTTPX](https://www.python-httpx.org/) | 两者处理已经给出的 URL，不负责从聊天中判断边界。`urlsplit` 只做组件拆分；插件另校验主机、端口和协议，采用 [`idna`](https://pypi.org/project/idna/) 的 UTS #46 转换。HTTPX 继续用于发送正文请求。 |
| [IANA 根区列表](https://www.iana.org/domains/root/files) / [Public Suffix List](https://publicsuffix.org/learn/) | 这里只需判断最后一段是否为已委派的顶级域名，不需要推断 `co.uk` 一类的注册边界。采用随包分发的 [IANA 快照](https://data.iana.org/TLD/tlds-alpha-by-domain.txt)，不在运行时联网下载，不查询 DNS。 |

消息中的链接按原顺序识别。开启「识别无协议头的链接」后，可使用 `x.com:8080?q=1#top`、`例子.中国/路径`、标准 IP、`localhost` 或 `//example.com/path`。未加 `//` 的裸域名按 IANA 快照筛选；带完整 `http://`、`https://` 的主机无需出现在快照中。更新快照时从 IANA 下载原始文本，保留首行的版本与时间，替换 `core/tlds-alpha-by-domain.txt` 后运行链接测试。

识别器以空白、引号和常见中文标点作边界。中文路径会保留，因此网址后接中文正文时请用空格或标点分隔；路径确实以 ASCII 句末标点结尾时，可以用尖括号引用。网址内含中文标点时请百分号编码。`report.zip` 这类和真实域名同形的文件名仍有歧义，介意误触发时可关闭无协议头识别。

完整 URL 校验不会使用聊天文本的断句规则：工具必须传完整 HTTP(S) URL，路径的大小写、末尾 `/`、查询及片段均保留。URL 的用户名/密码、非标准 IP 拼写和无效端口会被拒绝。

## 浏览器实例池

- 实例池与检测缓存为类级别状态，启动中 + 使用中 + 空闲实例共享总量上限；
- 达到上限的请求等待归还信号，而非无限启动新进程；取消安全（名额登记在无 await 的临界区内完成）；
- 无法启动的浏览器按真实路径记录（别名去重），10 分钟冷却后重试；
- 每个实例使用独立临时配置（带属主标记，清理只删除属主已退出的目录）。

## 正文抓取

- **HTTP 模式**：httpx 流式读取，初始地址和每一跳都校验实际主机；限制响应体 ≤10 MB、总时长 ≤ 处理超时；
- **浏览器模式**：复用截图服务实例池渲染，导航前校验入口，渲染后校验最终地址，再决定是否返回正文；
- 两种模式共用可读正文提取：移除 script/style/nav/footer 等干扰元素，按 `article → main → [role=main] → 常见类名 → body` 选择最长文本，按配置截断。

## 缓存

- 键 = SHA-256(URL + width + height + full_page + format + quality + wait_strategy + wait_time)[:32]；
- 有效期只在构造时换算一次（分钟 → 秒），修复旧版重复换算；
- 内存 LRU + 磁盘双层；v1.x 的仅按 URL 键控的旧文件保留在原目录，在列表中标记「旧版」并自然过期。

## 交付

- 原图通过 `Image.fromBytes` 以 base64 直发，不再写临时文件（修复旧版临时文件泄漏）；
- 支持交互视图的平台（`platform_meta.support_ui_interaction` 且宿主提供 `view_result`）额外发送结果卡片，缩略图以 data URL 内嵌在视图快照中（≤1 MiB 限制），历史卡片仅读取快照；不支持的平台发送常规图片消息；
- 自动识别模式下，「继续交给会话模型」开启时经 `context.send_message` 直接发送，事件继续传播给会话模型；关闭时由 handler 返回结果并结束本轮。

## 配置迁移

框架在插件代码运行前会按新 Schema 移除未知配置键。因此新 Schema 把旧版五个中文分组保留为隐藏的 `dict` 类型条目（框架对 `type: dict` 原样保留用户数据），插件首次运行时读取、迁移并删除它们，随后一次性 `save_config()`。

## 测试

- `tests/test_support.py` 桩替 `astrbot.api` 并直载核心模块，测试不触碰宿主数据目录；
- 127 项 Python 测试 + 7 项 Node 前端测试；`WEB_ANALYZER_BROWSER_TESTS=1` 启用本机 Chrome 集成测试（重定向、动态渲染、并发上限、实例故障重试、Cookie 隔离、带认证代理）。
