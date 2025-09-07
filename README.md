# 双语字幕生成器 - PyQt6桌面版

🎬 专业的双语字幕生成工具，使用本地Hunyuan模型，提供影院级翻译质量和美观的macOS原生界面。

![应用程序界面](screenshot.png)

## ✨ 核心功能

### 🖥️ 美观界面
- **macOS原生风格**：完美适配macOS设计语言
- **动态效果**：流畅的动画和交互反馈
- **拖拽支持**：直接拖拽SRT文件到界面
- **实时预览**：原文和翻译结果分标签页显示

### 🎯 智能翻译
- **本地AI驱动**：借助本地 Hunyuan 模型，提供高质量、有上下文感知能力的翻译，无需联网
- **多语言支持**：目前支持英语 (English)、日语 (Japanese)、韩语 (Korean) 作为源语言
- **双语格式保证**：确保每个字幕都包含原文和翻译
- **格式后处理**：自动修复AI输出的格式问题

### 🔧 优化特性
- **多样式支持**：影院级、流媒体、紧凑型、优雅型四种预设
- **自定义调节**：可调节原文和翻译的字体大小
- **结构保持**：完美保留原始 SRT 文件的时间轴和序列号
- **便捷导出**：一键保存处理完成的双语 SRT 文件，或直接复制内容到剪贴板

## 🚀 快速开始

### 1. 下载项目

```bash
# 克隆项目到本地
git clone https://github.com/zhaikong/bilingual-subtitle-generator.git

# 进入项目目录
cd bilingual-subtitle-generator
```

### 2. 环境准备

```bash
# 确保Python 3.8+
python --version

# 安装依赖
pip install -r requirements.txt
```

### 3. 启动Ollama服务

```bash
# 安装Ollama (如果未安装)
# 访问 https://ollama.com/ 下载安装

# 下载Hunyuan模型
ollama pull huihui_ai/hunyuan-mt-abliterated

# 确认服务运行
ollama list
```

### 4. 启动GUI应用

```bash
# 启动桌面应用
python3 subtitle_gui.py
```

## 📖 使用指南

### 基本操作流程

1. **选择文件**
   - 点击"选择SRT文件"按钮
   - 或直接拖拽SRT文件到界面

2. **设置参数**
   - 选择源语言（英语/日语/韩语）
   - 选择字幕样式预设
   - 调节字体大小（可选）

3. **开始翻译**
   - 点击"开始翻译"按钮
   - 观察进度指示器
   - 等待翻译完成

4. **预览结果**
   - 在"原文预览"标签页查看原始内容
   - 在"翻译结果"标签页查看双语字幕

5. **导出文件**
   - 点击"保存SRT文件"导出到本地
   - 或点击"复制到剪贴板"快速使用

## 🛠️ 技术栈

- **GUI框架**: [PyQt6](https://www.riverbankcomputing.com/software/pyqt/)
- **语言**: [Python 3.8+](https://www.python.org/)
- **AI 模型**: [本地 Hunyuan 模型](https://ollama.com/huihui_ai/hunyuan-mt-abliterated)
- **运行环境**: [Ollama](https://ollama.com/)

## 🧠 核心提示词工程 (Prompt Engineering)

为了确保 AI 生成的翻译质量达到"影院级"，我们设计了精密的提示词（Prompt），其核心策略包括：

1. **角色扮演 (Role-Playing)**：为 AI 指定专业角色："影院级双语字幕翻译专家"，强调工作成果需达到"信、达、雅"的最高标准。

2. **明确规则与约束 (Strict Rules & Constraints)**：清晰列出严格规则，如必须保留原始时间戳、采用"上原文、下译文"格式、输出纯净无杂质等。

3. **示例学习 (Few-Shot Learning)**：提供完美的输入/输出示例，让 AI 直观学习最终成果应该的样子。

通过这种方式，我们引导 AI 不仅是做一个"翻译者"，而是成为一个"字幕艺术的创造者"，从而获得更自然、更精准的翻译结果。

## 📁 项目结构

```
双语字幕生成器/
├── README.md              # 项目说明文档
├── requirements.txt       # Python依赖列表
├── subtitle_gui.py        # 主GUI界面
├── subtitle_translator.py # 翻译核心逻辑
└── subtitle_optimizer.py  # 字幕优化器
```

## 🔧 注意事项

- 确保 Ollama 服务正在运行，可以通过 `ollama list` 检查模型是否已加载
- 如果模型未加载，请运行 `ollama pull huihui_ai/hunyuan-mt-abliterated`
- 应用会自动连接到本地 Ollama 服务（端口 11434），无需 API 密钥
- 翻译速度取决于本地硬件性能，建议在较好的机器上运行
- 支持macOS原生拖拽操作，界面针对macOS进行了优化

## 📄 许可证

本项目采用 MIT 许可证。详情请参阅 LICENSE 文件。