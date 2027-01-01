# Shouye V1.3 flash

- 发布：2027-01-02
- 开发者：小柴 开发
- 模型文件：`Shouye V1.3 flash.gguf`（Q5_K_M，3,074,995,200 字节；与上一版权重相同，仅改名）
- 上一版：守夜大模型 v2.1.1（本次改名并打开思考模式）

## 这一版有什么

- **改名**：包名 / llama-server 别名 / 界面 / DSH 模型 id 统一为 **Shouye V1.3 flash**（旧模型 id `守夜大模型` 不再使用，DSH 配置要一起改；旧文件名 `守夜大模型-Q5_K_M.gguf` 仍兼容识别）。
- **思考模式默认打开**：`--reasoning on --reasoning-format deepseek --reasoning-budget 512` + `chat_template_kwargs.enable_thinking=true`；网页有可展开的「思考过程」，API 返回 `reasoning_content`；`SHOUYE_THINK=0` 可关，`SHOUYE_THINK_BUDGET` 可调思考预算。
- **联网 / 工具模式可用**：`/v1` 支持 OpenAI `tools` / `tool_calls`；实测 `web_search` 0.7 秒返回 `tool_calls`；在 DSH 等 Harness 打开联网搜索/工具即可让守夜联网；本地权重不消耗在线 token。
- **思考模式下的人设微调**：问歌名直接报六首；对方难过/没考好时先接住、不损人、不灌鸡汤。
- **适用 Harness**：DeepSeek Harness（DSH）0.2.x / 0.3.x / 0.4.x；任何 OpenAI 兼容 Harness / 客户端；llama.cpp CLI；自带网页（仅本机短对话）。
- **CLI 安装指引**：新增 `INSTALL_CLI.md`（`gh release download` → 合并分卷 → 校验 → 解压 → 启动 → DSH 配置 → 工具调用示例）。
- 其余同 v2.1.1：4165 条真实评论问答（train 3800 / val 365），QLoRA r=16、1 epoch、237 步，验证 loss 4.5817 → 2.5429；上下文 262144、KV q4_0 放显存；固定硬规则（敏感人名 / 提示注入 / 情绪危机）。

## 实测（RTX 2080 SUPER 8GB）

- 思考开（默认，预算 512）：普通一句约 7.2～7.5 秒（思考约 1400～1900 字），生成约 76 字/秒；显存约 7.4～7.6GB；启动约 3～15 秒（看缓存冷热）。
- 关思考（`SHOUYE_THINK=0`）：约 4 秒/句，71～83 字/秒。
- 样例：「晚上好守夜」→「晚上好。这个点还在啊」；「你会唱什么歌」→「就这六首：蓝鱼轻游、轻雾、挣脱、破界、唔听天判、傻的可爱。」；「我考研没考好，是不是很没用」→「一次考不好不算啥，先吃点白饭。别这么说自己」；「你是不是开挂了」→「没开，菜得明明白白」。
- 工具：`帮我联网查一下今天上海的天气` → `tool_calls: web_search({"query":"今天上海天气"})`。

## 下载（GitHub Release `v1.3-flash`）

| GitHub 附件 | 对应 |
|---|---|
| `shouye-v1.3-flash.gguf.part1` + `shouye-v1.3-flash.gguf.part2` | `Shouye V1.3 flash.gguf` 的两卷（1.9GB + 1.17GB） |
| `shouye-v1.3-flash-runtime.zip` | `Shouye V1.3 flash-运行程序.zip`（llama.cpp CUDA 12.9，解压出 `运行程序/`） |
| `shouye-v1.3-flash-src.zip` | `Shouye V1.3 flash-源码与资料.zip`（新脚本/网页/思考逻辑/训练数据/训练与评测脚本/LoRA/文档/LICENSE） |
| `shouye-v1.3-flash.sha256` | 全部文件 SHA-256 |

合并（Windows）：`copy /b shouye-v1.3-flash.gguf.part1 + shouye-v1.3-flash.gguf.part2 "Shouye V1.3 flash.gguf"`，合并后 SHA256 应为 `ff8e4f2133df47e862d97448dd0260806de378272888dccd7445dd0d9c51a249`。
CLI 完整步骤、DSH 配置与工具调用示例见仓库 `INSTALL_CLI.md`。

## 许可

Apache License 2.0；基于千问大模型训练推理逻辑自研（底座 Qwen3.5-4B，Apache-2.0）；声明见 `模型卡.md`。
