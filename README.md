# Shouye V1.3 flash

蓝色小肥鱼（大肥鱼 / 守夜）的本地对话大模型，在这台 RTX 2080 SUPER 8GB 的电脑上本地运行；**默认开思考模式**，也能接 Harness 的**联网 / 工具模式**。

- **名称**：Shouye V1.3 flash（守夜 / 蓝色小肥鱼 / 大肥鱼）
- **版本**：V1.3 flash（上一版叫「守夜大模型 v2.1.1」，本次改名并打开思考）
- **开发者署名**：小柴 开发
- **模型说明**：基于千问大模型训练推理逻辑自研（底座 Qwen3.5-4B，Apache-2.0）；QLoRA 微调 + GGUF Q5_K_M，详见 [模型卡.md](模型卡.md)
- **许可**：Apache License 2.0（见 `LICENSE`）

## 这一版变了什么

- **改名**：包名/模型别名/界面从「守夜大模型 v2.1.1」改为 **Shouye V1.3 flash**；llama-server 的 `--alias`、API 里的模型 id、DSH 路由里的模型 id 都改成 `Shouye V1.3 flash`。
- **思考模式默认打开**：`--reasoning on --reasoning-format deepseek --reasoning-budget 512`，请求带 `chat_template_kwargs.enable_thinking=true`；网页会把「思考过程」收在可展开的小块里，API 返回 `reasoning`（`reasoning_content`）。想关掉：`SHOUYE_THINK=0`；想调思考长短：`SHOUYE_THINK_BUDGET=384`（tokens，默认 512）。
- **联网 / 工具模式可用**：`http://127.0.0.1:8991/v1` 是标准 OpenAI 兼容端点，支持 `tools` / `tool_calls`（实测让模型调 `web_search`：`finish_reason=tool_calls`，0.7 秒返回 `{"query":"今天上海天气"}`）。在 DSH 等 Harness 里打开联网搜索 / 工具，就能让守夜用联网能力；本地权重本身不消耗在线模型 token。
- **思考模式下的人设小修**：问歌名直接报六首；对方说难过/没考好时先接住、不损人。
- 其余同 v2.1.1：4165 条真实评论问答（train 3800 / val 365）、QLoRA r=16 / 1 epoch / 237 步、验证 loss 4.5817 → 2.5429、上下文 262144、KV q4_0 放显存、固定硬规则（敏感人名 / 提示注入 / 情绪危机）。

## 实测（RTX 2080 SUPER 8GB）

- 启动：约 3～15 秒（看系统缓存冷热）；显存约 7.4～7.6GB（含桌面）。
- 思考模式（默认，预算 512 tokens）：普通一句约 **7.2～7.5 秒**（思考约 1400～1900 字），生成速度约 **76 字/秒**；思考长度受 `--reasoning-budget` 限制，到了预算会自动收束再答。
- 关思考（`SHOUYE_THINK=0`）：约 4 秒/句，回复略短；旧版是 71～83 字/秒。
- 思考开时人工抽查：
  - 「晚上好守夜」→「晚上好。这个点还在啊」
  - 「你会唱什么歌」→「就这六首：蓝鱼轻游、轻雾、挣脱、破界、唔听天判、傻的可爱。」
  - 「我考研没考好，是不是很没用」→「一次考不好不算啥，先吃点白饭。别这么说自己」
  - 「你是不是开挂了」→「没开，菜得明明白白」
- 工具调用实测：问「帮我联网查一下今天上海的天气」→ 返回 `tool_calls: web_search({"query":"今天上海天气"})`，并附带中文思考。
- 上下文：262144 原生上限；`SHOUYE_CTX=131072 SHOUYE_KV=q8_0` 更省显存；`SHOUYE_KVRAM=1` 把 KV 放内存（约 20 字/秒）；100 万 token 不支持。

## 适用的 Harness

| Harness / 客户端 | 用法 | 状态 |
|---|---|---|
| **DeepSeek Harness（DSH）0.2.x / 0.3.x / 0.4.x** | 在 `~/.dsh/profiles/<profile>/cordis.patch.yml` 里配 `shouye-local` provider（见下），模型 id `Shouye V1.3 flash`；DSH 的联网搜索/工具模式、`compaction-basic` 长对话压缩都可用 | 当前本机 DSH 0.4 已按此配置运行（0.4.0-rc.2 实测） |
| 任意 OpenAI 兼容 Harness / 客户端 | 直接连 `http://127.0.0.1:8991/v1`（OpenAI SDK、Open WebUI、Cherry Studio 等）；支持 `tools`、`reasoning_content` | 已实测 `/v1/chat/completions`（含 tools、thinking） |
| llama.cpp 命令行 | 用包里的 `运行程序/llama/llama-server.exe` 或你自己的 llama.cpp，参数见下 | 已实测 |
| 自带的 `启动守夜.bat` / 网页 | 双击启动，浏览器开 `http://127.0.0.1:8990`（只连本机、纯短对话，不联网搜索） | 已实测 |

> 注意：模型 id 从旧版 `守夜大模型` 改成了 `Shouye V1.3 flash`；DSH 配置里 `shouye-local.models[].id`、`agent-default-model.model`、`compaction-basic.modelPolicies[].model` 三处要一起改。旧文件名 `守夜大模型-Q5_K_M.gguf` 仍能自动识别，不用改。

## CLI 安装指引

完整版见 [INSTALL_CLI.md](INSTALL_CLI.md)。最短路径（Windows / PowerShell，装了 GitHub CLI）：

```powershell
gh release download v1.3-flash -R 499596849-jpg/shouye -D shouye-v1.3-flash
cd shouye-v1.3-flash
cmd /c copy /b shouye-v1.3-flash.gguf.part1 + shouye-v1.3-flash.gguf.part2 "Shouye V1.3 flash.gguf"
certutil -hashfile "Shouye V1.3 flash.gguf" SHA256   # 对照 shouye-v1.3-flash.sha256（应为 ff8e4f21…a249）
New-Item -ItemType Directory -Force shouye | Out-Null
tar -xf shouye-v1.3-flash-runtime.zip -C shouye
tar -xf shouye-v1.3-flash-src.zip -C shouye
New-Item -ItemType Directory -Force shouye\模型 | Out-Null
Move-Item "Shouye V1.3 flash.gguf" shouye\模型\
cd shouye
node 脚本\守夜.mjs      # 或双击 启动守夜.bat；打开 http://127.0.0.1:8990
```

不想用脚本、只想起 OpenAI 兼容服务 / 接 Harness：

```powershell
# 已经解压出 运行程序\llama\llama-server.exe 与 模型\Shouye V1.3 flash.gguf 后
运行程序\llama\llama-server.exe -m "模型\Shouye V1.3 flash.gguf" --alias "Shouye V1.3 flash" --host 127.0.0.1 --port 8991 -ngl 99 --jinja --reasoning on --reasoning-format deepseek --reasoning-budget 512
```

```bash
# Linux / macOS：用你自己的 llama.cpp 构建，参数同上（-m 指向 gguf）；--alias 保持 Shouye V1.3 flash
llama-server -m "Shouye V1.3 flash.gguf" --alias "Shouye V1.3 flash" --host 127.0.0.1 --port 8991 --jinja --reasoning on --reasoning-format deepseek --reasoning-budget 512
```

DSH 路由（`cordis.patch.yml`）：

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

然后把 `agent-default-model` 和 `compaction-basic` 里的 model 也指向 `Shouye V1.3 flash`（完整片段与核对命令见 [INSTALL_CLI.md](INSTALL_CLI.md)）；改完刷新/重启 DSH。

## 下载

GitHub Release：tag **`v1.3-flash`**，Release 名 **Shouye V1.3 flash**（模型拆两卷，每卷 < 2GB；附件为 ASCII 名）：

| GitHub 附件 | 对应 |
|---|---|
| `shouye-v1.3-flash.gguf.part1` + `shouye-v1.3-flash.gguf.part2` | `Shouye V1.3 flash.gguf` 的两卷（1.9GB + 1.17GB）；合并后 SHA256 = `ff8e4f2133df47e862d97448dd0260806de378272888dccd7445dd0d9c51a249`（与旧版同一份权重） |
| `shouye-v1.3-flash-runtime.zip` | `Shouye V1.3 flash-运行程序.zip`（llama.cpp CUDA 12.9，解压出 `运行程序/`） |
| `shouye-v1.3-flash-src.zip` | `Shouye V1.3 flash-源码与资料.zip`（启动脚本、网页、新的人设与思考逻辑、训练数据、训练/评测脚本、LoRA 适配器、文档、LICENSE） |
| `shouye-v1.3-flash.sha256` | 全部文件校验值（同时列了 GitHub 的 ASCII 附件名与本机中文文件名，哈希一一对应） |

本机 / NAS 目录（完整单文件）：`Shouye V1.3 flash/` —— `Shouye V1.3 flash.gguf`、`Shouye V1.3 flash-运行程序.zip`、`Shouye V1.3 flash-源码与资料.zip`、`Shouye V1.3 flash.sha256`、README / 模型卡 / INSTALL_CLI / LICENSE / 发布说明。

## 目录

| 路径 | 说明 |
|---|---|
| `启动守夜.bat` | 一键启动（Windows） |
| `脚本/守夜.mjs` | 启动 llama-server + 人设/思考/对话网页（默认开思考） |
| `模型/Shouye V1.3 flash.gguf`（或 `模型/守夜大模型-Q5_K_M.gguf`） | 成品模型（Q5_K_M，约 2.9GB） |
| `运行程序/llama/` | llama.cpp（CUDA 12.9 构建） |
| `训练数据/` | 脱敏后的真实问答：`守夜问答.json`、`train.jsonl`、`val.jsonl` |
| `训练/` | `train_qlora.py`、`评测.py`、LoRA 适配器、训练日志 |
| `INSTALL_CLI.md` | CLI 安装 / 合并校验 / DSH 接入 / 工具调用示例 |
| `LICENSE` / `模型卡.md` | Apache-2.0 原文；千问底座、许可与自研训练推理说明 |

## 评测结果

- 同一批 64 条验证问题的验证 loss（仅回复 token）：4.5817 → **2.5429**（约 −44.5%）
- 问答样例见上「实测」；训练细节与局限见 [模型卡.md](模型卡.md)。

## 许可与修改声明

- 本仓库的微调适配器与合并产物按 **Apache License 2.0** 提供，全文见 `LICENSE`。
- 模型说明：基于千问大模型训练推理逻辑自研（底座 **Qwen3.5-4B**，Apache-2.0）；基于底座权重做 QLoRA 微调、合并适配器并量化为 GGUF Q5_K_M。详见 `模型卡.md`。
- 分发时请保留 `LICENSE` 与 `模型卡.md` 中的来源与修改声明。
