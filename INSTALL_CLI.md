# Shouye V1.3 flash · CLI 安装指引

> 适用于：命令行手动装、脚本/CI 装、AI 助手代装。Windows 为主；Linux / macOS 用你自己的 llama.cpp 构建即可。
> 默认开思考模式；同一个 `/v1` 端点也支持 `tools`（Harness 的联网 / 工具模式）。

## 0. 你需要什么

- Windows 10/11 x64、NVIDIA 显卡（CUDA 12.9 运行程序包；8GB 显存可跑 Q5_K_M，实测 RTX 2080 SUPER 8GB 显存占用约 7.4～7.6GB）；Linux / macOS 用自己编的 llama.cpp。
- Node.js 22+（只有用 `脚本/守夜.mjs` 或 `启动守夜.bat` 的网页需要；只跑 `llama-server` 不需要）。
- `gh`（GitHub CLI，已 `gh auth login`）或 `curl`；解压工具（Windows 自带 `tar` 即可解 zip）。

## 1. 下载（GitHub Release `v1.3-flash`）

```powershell
gh release download v1.3-flash -R 499596849-jpg/shouye -D shouye-v1.3-flash
cd shouye-v1.3-flash
```

没有 `gh` 时用 curl（Windows PowerShell）：

```powershell
$R = "https://github.com/499596849-jpg/shouye/releases/download/v1.3-flash"
foreach ($f in @("shouye-v1.3-flash.gguf.part1","shouye-v1.3-flash.gguf.part2","shouye-v1.3-flash-runtime.zip","shouye-v1.3-flash-src.zip","shouye-v1.3-flash.sha256")) {
  curl.exe -L -o $f "$R/$f"
}
```

## 2. 合并模型 + 校验

```powershell
cmd /c copy /b shouye-v1.3-flash.gguf.part1 + shouye-v1.3-flash.gguf.part2 "Shouye V1.3 flash.gguf"
certutil -hashfile "Shouye V1.3 flash.gguf" SHA256
Get-Content shouye-v1.3-flash.sha256
```

合并后的模型 SHA256 应为：

```
ff8e4f2133df47e862d97448dd0260806de378272888dccd7445dd0d9c51a249  Shouye V1.3 flash.gguf
```

（与旧版 `守夜v2.1.1.gguf` 是同一份权重，只是文件改名；分卷 part1 / part2 与运行程序 zip 的校验值见 `shouye-v1.3-flash.sha256`。）

Linux / macOS 合并：

```bash
cat shouye-v1.3-flash.gguf.part1 shouye-v1.3-flash.gguf.part2 > "Shouye V1.3 flash.gguf"
sha256sum "Shouye V1.3 flash.gguf"
```

## 3. 解压出可运行目录

```powershell
New-Item -ItemType Directory -Force shouye | Out-Null
tar -xf shouye-v1.3-flash-runtime.zip -C shouye   # 解出 运行程序/llama/llama-server.exe 等
tar -xf shouye-v1.3-flash-src.zip -C shouye       # 解出 启动守夜.bat、脚本/、训练数据/、训练/、文档
New-Item -ItemType Directory -Force shouye\模型 | Out-Null
Move-Item "Shouye V1.3 flash.gguf" shouye\模型\
```

（旧文件名 `守夜大模型-Q5_K_M.gguf` 也能被自动识别；随便放哪个在 `shouye\模型\` 都行。）

## 4. 启动

### 方式 A：网页 / 一键（Windows）

```powershell
cd shouye
node 脚本\守夜.mjs
# 或双击 启动守夜.bat
# 浏览器打开 http://127.0.0.1:8990
```

- 默认思考模式开（`--reasoning on --reasoning-budget 512`），网页答案上方有可展开的「思考过程」。
- 关思考：`$env:SHOUYE_THINK="0"; node 脚本\守夜.mjs`；调思考预算：`$env:SHOUYE_THINK_BUDGET="384"`。
- 其他环境变量：`SHOUYE_CTX=131072`、`SHOUYE_KV=q8_0`、`SHOUYE_KVRAM=1`、`SHOUYE_MODEL=<gguf 路径>`。
- 只连本机 127.0.0.1:8990 / 8991；不消耗在线模型 token。

### 方式 B：只起 OpenAI 兼容服务（接 DSH / 任意 Harness）

```powershell
cd shouye
运行程序\llama\llama-server.exe -m "模型\Shouye V1.3 flash.gguf" --alias "Shouye V1.3 flash" `
  --host 127.0.0.1 --port 8991 -ngl 99 -c 262144 -ctk q4_0 -ctv q4_0 -fa on -np 1 `
  --jinja --reasoning on --reasoning-format deepseek --reasoning-budget 512
```

Linux / macOS（自己的 llama.cpp 构建）：

```bash
llama-server -m "Shouye V1.3 flash.gguf" --alias "Shouye V1.3 flash" \
  --host 127.0.0.1 --port 8991 --jinja --reasoning on --reasoning-format deepseek --reasoning-budget 512
```

测试：

```powershell
curl.exe -s http://127.0.0.1:8991/v1/chat/completions -H "Content-Type: application/json" -d '{\"messages\":[{\"role\":\"user\",\"content\":\"晚上好守夜\"}],\"chat_template_kwargs\":{\"enable_thinking\":true}}'
```

正常会返回 `choices[0].message.reasoning_content`（思考）与 `content`（回复）。

## 5. 接入 DSH（DeepSeek Harness）

在 `~/.dsh/profiles/<profile>/cordis.patch.yml`（当前桌面版是 `~/.dsh/profiles/desktop/cordis.patch.yml`）里加 provider：

```yaml
      shouye-local:
        displayName: Shouye V1.3 flash（本机）
        api: openai-completions
        baseURL: http://127.0.0.1:8991/v1
        headers:
          Authorization: Bearer local-shouye
        models:
          - id: Shouye V1.3 flash
            name: Shouye V1.3 flash · 小柴 开发
            contextWindow: 262144
            maxTokens: 32768
            input:
              - text
```

把默认模型和长对话压缩也指到它（`model: Shouye V1.3 flash`）：

```yaml
- id: agent-default-model
  name: "@deepseek-ai/dsh-agent-default-model"
  config:
    provider: shouye-local
    model: Shouye V1.3 flash
- id: compaction-basic
  name: "@deepseek-ai/dsh-compaction-basic"
  config:
    modelPolicies:
      - provider: shouye-local
        model: Shouye V1.3 flash
        thresholdRatio: 0.9
        headroomTokens: 16384
        maxTokens: 4096
        minSummaryTokens: 1024
        quoteTokens: 4096
```

校验（改完重启/刷新 DSH）：

```powershell
# 看 8991 是否活着
curl.exe -s http://127.0.0.1:8991/health
# 看 DSH 配置里三处 model 是否都是 Shouye V1.3 flash
Select-String -Path "$env:USERPROFILE\.dsh\profiles\desktop\cordis.patch.yml" -Pattern 'Shouye V1.3 flash'
```

> 旧配置里写的 `守夜大模型` 是旧模型 id，改名为 `Shouye V1.3 flash` 后要一起改，否则 DSH 会报找不到模型。
> 适用 Harness：DSH 0.2.x / 0.3.x / 0.4.x（本机 0.4 已用）；以及任何 OpenAI 兼容 Harness / 客户端。DSH 的联网搜索 / 工具模式可用（模型支持 `tools`）。

## 6. 联网 / 工具调用（Harness 侧）

模型本身不直接发 HTTP 请求；联网由 Harness 的工具提供，模型负责发出 `tool_calls`。实测：

```powershell
curl.exe -s http://127.0.0.1:8991/v1/chat/completions -H "Content-Type: application/json" -d "{\"messages\":[{\"role\":\"user\",\"content\":\"帮我联网查一下今天上海的天气\"}],\"tools\":[{\"type\":\"function\",\"function\":{\"name\":\"web_search\",\"description\":\"联网搜索\",\"parameters\":{\"type\":\"object\",\"properties\":{\"query\":{\"type\":\"string\"}},\"required\":[\"query\"]}}}],\"tool_choice\":\"auto\",\"chat_template_kwargs\":{\"enable_thinking\":true}}"
```

返回 `finish_reason: "tool_calls"`，`message.tool_calls[0].function.name = "web_search"`，`arguments = {"query":"今天上海天气"}`。
在 DSH 里就是打开联网搜索 / 工具（或任何带 web_search 工具的 Agent Harness），让守夜自己调工具；搜索结果由 Harness 回填后，守夜再接着答。

## 7. 常见问题

| 现象 | 处理 |
|---|---|
| `invalid argument: V1.3` | 命令行里 `--alias` 带空格没加引号；写成 `--alias "Shouye V1.3 flash"`（或直接用 `脚本/守夜.mjs`，它用数组传参没这问题） |
| 回复只有思考、没有正文 | 思考吃光了 `max_tokens`；加大 `max_tokens`（网页默认 1400），或把 `--reasoning-budget` 调小（如 384），或 `SHOUYE_THINK=0` |
| 觉得思考太慢 | `SHOUYE_THINK_BUDGET=384` 或 `SHOUYE_THINK=0`（约 4 秒/句） |
| 显存不够 | `SHOUYE_CTX=131072 SHOUYE_KV=q8_0`；或 `SHOUYE_KVRAM=1` 把 KV 放内存（约 20 字/秒） |
| 端口被占 | 关掉旧的 `守夜.mjs` / `llama-server.exe`（任务管理器或 `Get-Process llama-server | Stop-Process`） |
| DSH 找不到模型 | 检查 DSH 配置三处 model 是否都改成 `Shouye V1.3 flash`，并确认 8991 的 `/health` 正常 |
