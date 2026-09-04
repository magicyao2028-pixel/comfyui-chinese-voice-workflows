# ComfyUI 对接文档

## 画布文件与 API 模板

`workflows/` 中的 JSON 保存节点位置、连线和控件值，用于界面导入。`api/` 中的 JSON 是节点编号到执行配置的映射，用于程序提交；不要把两者混用。

三份 API 模板的编号一致：

| 编号 | 功能 | 常改字段 |
|---|---|---|
| 1 | 模型加载 | model、dtype、device、attention、decode_mode、download_if_missing |
| 2 | 设计／克隆／导演 | text、instruction（设计／导演）、seed、cfg_scale、max_new_tokens |
| 3 | 保存音频 | filename_prefix |
| 4 | 参考录音（克隆／导演） | audio |
| 5 | Whisper（克隆／导演） | language、download_if_missing |

例如 `graph["2"]["inputs"]["text"]` 修改台词。接口字段不能翻译成中文。

## 最小接入流程

本机服务地址示例为 `http://127.0.0.1:8188`，实际端口以运行中的 ComfyUI 为准。

1. `GET /object_info`：检查 API 图使用的节点是否存在。
2. 准备录音：复制到服务器的 `ComfyUI/input/`，并把 `audio` 设置为目录内文件名；该字段不是调用者电脑的绝对路径。
3. `POST /prompt`：提交 `{"prompt": graph, "client_id": "unique-id"}`，保存响应 `prompt_id`。
4. `GET /history/{prompt_id}`：查询该任务。尚未出现在历史中不代表失败，可以结合 `GET /queue` 判断是否排队。
5. 成功后读取 `outputs` 中 `audio` 数组的 `filename`、`subfolder`、`type`。
6. `GET /view?filename=...&subfolder=...&type=output`：按历史响应中的实际字段下载音频，查询值需要 URL 编码。

如果提交返回 `node_errors`，应先修正图；执行错误在历史 `status` 与消息中检查。查询超时不等于任务取消，不应自动重复提交。

以上接口见 [ComfyUI 官方路由文档](https://docs.comfy.org/development/comfyui-server/comms_routes)。不同自定义保存节点可能使用不同输出结构；本包使用 ComfyUI 的 `SaveAudio`。

## 可直接运行的 Python 示例

示例只用 Python 标准库。从本项目根目录执行。默认仅展示待提交图，不访问服务、不生成：

```sh
python examples/call_comfyui.py --mode design --text "欢迎来到我们的故事。" --instruction "温暖自然的成年女性，普通话标准。"
```

检查台词和参数后，加 `--submit` 才实际调用本机模型：

```sh
python examples/call_comfyui.py --mode design --text "欢迎来到我们的故事。" --instruction "温暖自然的成年女性，普通话标准。" --submit
```

克隆或导演前，将包内 `examples/BreezeTTS2_reference_demo.flac` 复制到服务器 input 目录：

```sh
python examples/call_comfyui.py --mode clone --reference-name BreezeTTS2_reference_demo.flac --reference-text "你好，欢迎来到声音工作室。今天，我们一起把故事讲给世界听。" --text "故事才刚刚开始。" --submit
python examples/call_comfyui.py --mode direction --reference-name BreezeTTS2_reference_demo.flac --reference-text "你好，欢迎来到声音工作室。今天，我们一起把故事讲给世界听。" --text "故事才刚刚开始。" --instruction "温柔期待，语速稍慢。" --submit
```

提供 `--reference-text` 时，示例会自动绕过 Whisper；省略时沿用模板的 Whisper 转写连线。`--allow-download` 允许缺模型时下载，默认不下载。`--server` 指定服务地址，`--timeout` 指定轮询等待秒数。下载文件保存在本地 `generated/<prompt_id>/`，不会覆盖已有文件。

该示例不负责安装节点、启动服务或上传参考文件。首次使用先完成安装指南。重新运行相同图可能命中 ComfyUI 缓存，需要新随机结果时使用不同的 `--seed`。

## 接入既有 MCP 服务

用户原有本地 MCP 服务具备以下调用链。这些是既有适配器工具名，不是 ComfyUI 自带接口；本仓库没有捆绑该共享服务的完整源码或个人配置。

```text
comfyui_prepare_breeze_tts
    → 展示模式、台词、声音要求、参考素材与参数
    → 用户明确确认
comfyui_run_breeze_tts
    → comfyui_get_status
    → comfyui_get_output
```

若已有此适配器，可将三份 API 模板分别配置到 `design`、`clone`、`direction`。若准备接口返回一次性 preparation ID 或确认词，应使用当次返回值，不在文档中写死。工具参数以所连接 MCP 服务公布的 schema 为准。

新的集成应把准备与提交拆开，避免预览时意外生成；保持用户确认后才提交的调用规则。本机不同项目可以共用服务，但远程机器的 `127.0.0.1` 指向远程机器自身。部署公网服务还涉及鉴权、网络配置及模型商业许可，不属于本包的默认安装方式。
