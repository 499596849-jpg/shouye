# AGENTS.md · Shouye V1.3 flash 安装指引（给 AI 助手）

用户要把 **Shouye V1.3 flash** 装到本机（Windows + NVIDIA 显卡）。目标：下载合并模型、校验、解压、跑起来（网页 8990 / OpenAI 兼容 8991），可选接 DSH。全程只读公开仓库与 Release，不要碰用户其它文件。

## 最短路径（Windows / PowerShell）

```powershell
# 1) 下载（需 gh 已登录；没有 gh 就用 curl，见 INSTALL_CLI.md）
gh release download v1.3-flash -R 499596849-jpg/shouye -D shouye-v1.3-flash
cd shouye-v1.3-flash
# 2) 合并两卷 + 校验（必须等于 ff8e4f2133df47e862d97448dd0260806de378272888dccd7445dd0d9c51a249）
cmd /c copy /b shouye-v1.3-flash.gguf.part1 + shouye-v1.3-flash.gguf.part2 "Shouye V1.3 flash.gguf"
certutil -hashfile "Shouye V1.3 flash.gguf" SHA256
# 3) 解压
New-Item -ItemType Directory -Force shouye | Out-Null
tar -xf shouye-v1.3-flash-runtime.zip -C shouye
tar -xf shouye-v1.3-flash-src.zip -C shouye
New-Item -ItemType Directory -Force shouye\模型 | Out-Null
Move-Item "Shouye V1.3 flash.gguf" shouye\模型\
# 4) 启动（默认思考开；约 7 秒/句；`SHOUYE_THINK=0` 可关）
cd shouye
node 脚本\守夜.mjs
```

验证：`http://127.0.0.1:8990/api/status` 返回 `ready:true, name:"Shouye V1.3 flash", thinking:true, thinkBudget:512, tools:true`；`http://127.0.0.1:8991/health` 返回 200。

## 接 DSH（DeepSeek Harness 0.2.x / 0.3.x / 0.4.x）

在 `~/.dsh/profiles/<profile>/cordis.patch.yml` 加 `shouye-local` provider，并把 `agent-default-model`、`compaction-basic` 的 model 指向 `Shouye V1.3 flash`（完整 YAML 见 `INSTALL_CLI.md` 第 5 节）。改完刷新/重启 DSH。**模型 id 是 `Shouye V1.3 flash`**，不是旧的 `守夜大模型`。

## 边界

- 只从 `https://github.com/499596849-jpg/shouye`（Release `v1.3-flash`）下载；不要从第三方镜像取权重。
- 不要替用户改其它 DSH 配置/人格/记忆；`cordis.patch.yml` 先备份再改。
- 不把 API key / 私密聊天写进日志或回复。
- 显存 8GB 可跑；不够时让用户设 `SHOUYE_CTX=131072` `SHOUYE_KV=q8_0` 或 `SHOUYE_KVRAM=1`。
