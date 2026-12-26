# 来源与使用说明

- 模型：[BreezeBlue/Breeze-TTS-2](https://huggingface.co/BreezeBlue/Breeze-TTS-2)。模型及其使用应查阅[模型许可证](https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE)。本包不重新授权模型权重或模型输出。
- 自定义节点：[Saganaki22/ComfyUI-Breeze-TTS-2](https://github.com/Saganaki22/ComfyUI-Breeze-TTS-2)，基线提交 `0aaa6fd8a4694a9b504970ade4078be2d4620a0a`，上游代码采用 Apache-2.0。本包通过链接引用，不附带节点源码或其权重。
- 模型适配权重：[drbaph/Breeze-TTS-2-comfyui](https://huggingface.co/drbaph/Breeze-TTS-2-comfyui)。
- 自动转写：[openai/whisper-large-v3-turbo](https://huggingface.co/openai/whisper-large-v3-turbo)。
- 工作流源文件：2026-09-04 用户本地 BreezeTTS2 配置成果，包含三合一画布、三套独立画布及其 API 模板；本包保持这些 JSON 原样并记录 SHA-256。
- 中文文档与 API 示例：本次围绕用户既有工作流新增整理。包内没有将底层模型、上游节点或原有中文 README 声称为本项目原创。
- `examples/*.flac` 为已有工作流生成的合成测试音频。`BreezeTTS2_reference_demo.flac` 是设计样音的副本，用来满足克隆和导演模板的默认参考输入。

## 模型许可核对（2026-09-04）

已查阅上游 2026-09-01 更新的 BreezeBlue Research and Non-Commercial License Agreement 1.1。其许可范围为研究与非商业使用；商业使用模型或其输出需要另行获得书面许可，没有针对小创作者或内容变现的默认豁免。合成输出的所有权不取消这些限制。

上游允许带来源说明的非商业评测结果与示例发布。包内样音以非商业技术演示素材提供，不授予商业音频素材许可。请参阅[上游许可证原文](https://huggingface.co/BreezeBlue/Breeze-TTS-2/blob/main/LICENSE)，本说明不替代原文。

项目名称使用“中文配音工作流工具包”；Breeze TTS 2 仅用于说明所对接模型。本项目不代表 BreezeBlue 或节点作者，不是官方发行版。

## 项目许可范围

贡献者拥有权利的原创文档、工作流编排和项目代码（含 Python 示例、校验脚本、测试与 CI 配置）采用 [MIT + NO CLAUDE License（MITNC-1.0）](LICENSE)。该许可明确不涵盖第三方节点、模型、tokenizer 权重和 `examples/*.flac` 模型输出。使用真人录音时应具有必要权利与明确同意。

MITNC-1.0 covers only original documentation, workflow arrangements and project
code to the extent owned by the contributors. Project code includes Python
examples, validation scripts, tests and CI configuration. The license excludes
third-party models, weights (including tokenizer weights), node implementations
and generated audio files in `examples/*.flac`.
