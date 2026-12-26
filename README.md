# 中文配音工作流工具包 · ComfyUI

[![Project license MITNC-1.0](https://img.shields.io/badge/project-MITNC--1.0-blue)](LICENSE)
[![CI](https://github.com/magicyao2028-pixel/comfyui-chinese-voice-workflows/actions/workflows/ci.yml/badge.svg)](https://github.com/magicyao2028-pixel/comfyui-chinese-voice-workflows/actions/workflows/ci.yml)

面向中文旁白、角色台词和短剧配音学习与评测的 ComfyUI 工作流合集。包含声音设计、声音克隆、声音导演三种模式，以及共享模型加载器的三合一画布。

**中文画布 · 中文参数手册 · 附参考样音 · 三套 API 模板。** 安装节点与模型后即可导入使用，不需要自行搭建连线。

[MIT + NO CLAUDE License（MITNC-1.0）](LICENSE) 仅适用于贡献者拥有权利的原创文档、工作流编排和项目代码（含 Python 示例、校验脚本、测试与 CI 配置）。第 2 条列明排除对象和使用限制。第三方节点、模型、权重及 `examples/*.flac` 样音均不在授权范围内，详见[项目许可范围](THIRD_PARTY_NOTICES.md#项目许可范围)。

> 使用范围：模型当前采用研究与非商业许可证。商业配音、变现内容或商业使用模型输出需要另行取得 BreezeBlue 书面授权；本项目许可证不提供这些权利。参见[来源与许可证说明](THIRD_PARTY_NOTICES.md)。

本项目负责工作流整合、中文操作说明和 API 接入示例。语音模型来自 [BreezeBlue/Breeze-TTS-2](https://huggingface.co/BreezeBlue/Breeze-TTS-2)，自定义节点来自 [Saganaki22/ComfyUI-Breeze-TTS-2](https://github.com/Saganaki22/ComfyUI-Breeze-TTS-2)。

## 选哪个模式

| 模式 | 输入 | 适合用途 |
|---|---|---|
| 声音设计 | 台词＋音色描述 | 为新角色建立声音、生成旁白 |
| 声音克隆 | 参考录音＋新台词＋参考录音原文 | 让已有音色说新内容 |
| 声音导演 | 克隆输入＋文字表演要求 | 指导同一音色的情绪、语气、语速 |

克隆与导演工作流接有 Whisper，可自动转写参考录音；生成前应检查转写是否准确。导演模式使用文字指导，不是精确复制表演的变声器。

## 快速开始

1. 按[安装指南](docs/安装指南.md)安装节点并准备模型。
2. 将 [01_声音设计.json](workflows/01_声音设计.json) 拖入 ComfyUI，填写台词和音色描述后运行。
3. 尝试克隆或导演前，将 [合成参考样音](examples/BreezeTTS2_reference_demo.flac) 复制到 `ComfyUI/input/`，或在加载音频节点上传自己的参考素材。
4. 音频保存在 `ComfyUI/output/BreezeTTS2/`，输出格式为 FLAC。

初次使用优先打开独立工作流。三合一画布默认仅启用声音设计；切换分支的方法见[工作流说明](docs/工作流说明.md)。

## 文件入口

| 内容 | 路径 |
|---|---|
| 三合一画布 | [00_三合一_默认声音设计.json](workflows/00_三合一_默认声音设计.json) |
| 三套独立画布 | [workflows](workflows/) |
| 三套程序调用模板 | [api](api/) |
| 节点、模型和依赖安装 | [安装指南](docs/安装指南.md) |
| 中文操作教程 | [工作流说明](docs/工作流说明.md) |
| 节点与参数中英对照 | [中文参数对照](docs/中文参数对照.md) |
| HTTP API 与现有 MCP 对接 | [ComfyUI 对接文档](docs/ComfyUI对接.md) |
| 可运行的 API 示例 | [examples/call_comfyui.py](examples/call_comfyui.py) |
| 既有实测记录与本次检查范围 | [验证记录](docs/验证记录.md) |
| 来源和许可证边界 | [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) |

## 离线完整性检查

仓库自带可重复执行的发布检查。它会核对七份画布／API JSON 的结构和 SHA-256、节点引用、默认停用分支、本地文档链接、样音证据哈希，以及公开文本中的本机路径和常见密钥格式。

```sh
python scripts/validate_package.py
python -m unittest discover -s tests -v
```

两条命令都只读取仓库文件，不加载模型、不连接 ComfyUI，也不会提交生成任务。持续集成在 Python 3.10 和 3.13 上执行相同检查，并额外运行设计、克隆、导演三种命令行预览。

## 当前基线

工作流以节点版本 **1.4.2**、提交 `0aaa6fd8a4694a9b504970ade4078be2d4620a0a` 为基线，使用 BF16 模型、SDPA 注意力、eager 解码，自动下载默认关闭。中文化覆盖画布标题、操作文档、参数解释和示例台词；运行字段保留原英文，方便导入和维护。

2026-09-04 的已有本地记录包含设计、克隆、导演各一次 API 生成成功；本发布整理未重新生成音频。现有 MCP 通过了准备检查，但不能据此声称发布包自带完整 MCP 服务。详见验证记录。

## 已知限制

- 不包含模型权重；参考样音为模型合成素材，不代表真人授权录音。
- 多说话人、INT8、CUDA Graphs 不在这套工作流的已验证范围内。
- 固定 seed 有助于复现，不保证跨设备、跨版本逐采样一致。
- 情绪、停顿和音色相似度需要试听判断，工作流连通不等于表演效果达标。
- 工作流已有中文标题；没有修改 ComfyUI 全局界面或自定义节点的字段名。
