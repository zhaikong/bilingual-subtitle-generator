#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
双语字幕翻译器 - 核心翻译模块
使用本地Hunyuan模型进行高质量字幕翻译
"""

import re
import json
import requests
import time
from typing import List, Tuple, Optional
from dataclasses import dataclass
from pathlib import Path


@dataclass
class SubtitleBlock:
    """字幕块数据结构"""
    index: int
    start_time: str
    end_time: str
    text: str
    translation: str = ""


class SubtitleTranslator:
    """专业字幕翻译器"""
    
    def __init__(self, ollama_url: str = "http://localhost:11434"):
        self.ollama_url = ollama_url
        self.model_name = "huihui_ai/hunyuan-mt-abliterated"
        self.chunk_size = 25  # 每次处理的字幕条数
        
    def parse_srt(self, srt_content: str) -> List[SubtitleBlock]:
        """解析SRT字幕文件"""
        blocks = []
        
        # 清理内容并分割
        srt_content = srt_content.strip()
        subtitle_blocks = re.split(r'\n\s*\n', srt_content)
        
        for block in subtitle_blocks:
            if not block.strip():
                continue
                
            lines = block.strip().split('\n')
            if len(lines) < 3:
                continue
                
            try:
                # 解析序号
                index = int(lines[0].strip())
                
                # 解析时间戳
                time_line = lines[1].strip()
                if '-->' not in time_line:
                    continue
                    
                start_time, end_time = time_line.split('-->')
                start_time = start_time.strip()
                end_time = end_time.strip()
                
                # 解析文本（可能多行）
                text_lines = lines[2:]
                text = '\n'.join(text_lines).strip()
                
                if text:  # 只添加有文本的字幕块
                    blocks.append(SubtitleBlock(
                        index=index,
                        start_time=start_time,
                        end_time=end_time,
                        text=text
                    ))
                    
            except (ValueError, IndexError) as e:
                print(f"解析字幕块时出错: {block[:50]}... - {e}")
                continue
                
        return blocks
    
    def create_translation_prompt(self, blocks: List[SubtitleBlock], source_lang: str = "英语") -> str:
        """创建专业的翻译提示词"""
        
        # 构建字幕内容
        srt_content = ""
        for block in blocks:
            srt_content += f"{block.index}\n"
            srt_content += f"{block.start_time} --> {block.end_time}\n"
            srt_content += f"{block.text}\n\n"
        
        prompt = f"""# 🎬 影院级双语字幕翻译专家

**身份背景：** 
你是腾讯混元大模型，专精中文翻译的顶级AI助手。作为专业的影视字幕翻译专家，你拥有深厚的中英文功底和丰富的影视文化背景，擅长制作影院级双语字幕。

**核心使命：** 
将{source_lang}字幕翻译为自然流畅、符合中国观众观看习惯的高质量中文字幕。

**翻译原则：**
1. **文化本土化：** 充分发挥中文优势，使用地道的中文表达，避免翻译腔
2. **情感传递：** 保持原文的语气、情感和节奏感
3. **观众友好：** 考虑中国观众的理解习惯，适当调整文化背景差异
4. **字幕特性：** 简洁明了，易于快速阅读理解
5. **字数控制：** 中文翻译控制在合适长度，避免字幕过长影响观看

**严格格式要求：**
- 原{source_lang}文本保持第一行
- 中文翻译置于第二行  
- 序号和时间戳绝对不变
- 无任何额外说明文字
- 输出纯净的SRT格式
- 禁止使用HTML标签（如<font>、<outline>等）
- 只输出纯文本内容

**翻译质量标准：**
✅ 自然流畅的中文表达
✅ 准确传达原文含义
✅ 保持角色语言特色
✅ 符合影视对白习惯
✅ 字数适中，便于阅读

**格式示例：**
输入：
```
1
00:00:01,000 --> 00:00:03,000
I need to get out of here.
```

正确输出（纯文本）：
```
1
00:00:01,000 --> 00:00:03,000
I need to get out of here.
我必须离开这里。
```

❌ 错误格式（禁止）：
```
1
00:00:01,000 --> 00:00:03,000
<font size="14">I need to get out of here.</font>
<font size="18">我必须离开这里。</font>
```

**待处理内容：**
```srt
{srt_content.strip()}
```

请严格按照上述要求进行翻译，确保输出格式完全正确。"""

        return prompt
    
    def translate_chunk(self, blocks: List[SubtitleBlock], source_lang: str = "英语") -> List[SubtitleBlock]:
        """翻译一个字幕块组"""
        prompt = self.create_translation_prompt(blocks, source_lang)
        
        try:
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": 0.05,  # 降低随机性，提高一致性
                        "top_p": 0.85,
                        "repeat_penalty": 1.05,
                        "num_predict": 8192,
                        "num_ctx": 4096,
                        "seed": 42  # 固定种子保证一致性
                    }
                },
                timeout=300  # 5分钟超时
            )
            
            if response.status_code != 200:
                raise Exception(f"Ollama API 请求失败: {response.status_code}")
                
            result = response.json()
            translated_content = result.get("response", "")
            
            # 清理输出
            translated_content = self.clean_translation_output(translated_content)
            
            # 解析翻译结果
            translated_blocks = self.parse_bilingual_srt(translated_content)
            
            # 确保翻译结果包含原文 - 关键修复
            if len(translated_blocks) == len(blocks):
                for i, (original_block, translated_block) in enumerate(zip(blocks, translated_blocks)):
                    # 如果翻译块没有原文，使用原始块的文本
                    if not translated_block.text or translated_block.text == translated_block.translation:
                        translated_block.text = original_block.text
                    # 如果翻译块没有翻译，尝试从翻译块的文本中提取
                    if not translated_block.translation:
                        translated_block.translation = translated_block.text
                        translated_block.text = original_block.text
            else:
                # 如果数量不匹配，手动组合
                for i, original_block in enumerate(blocks):
                    if i < len(translated_blocks):
                        translated_blocks[i].text = original_block.text
                        # 如果翻译为空，使用解析到的文本作为翻译
                        if not translated_blocks[i].translation:
                            translated_blocks[i].translation = translated_blocks[i].text
                            translated_blocks[i].text = original_block.text
                    else:
                        # 缺少翻译的情况
                        original_block.translation = "[翻译缺失]"
                        translated_blocks.append(original_block)
            
            return translated_blocks
            
        except Exception as e:
            print(f"翻译出错: {e}")
            # 返回原始块，但添加错误标记
            for block in blocks:
                block.translation = f"[翻译失败: {str(e)}]"
            return blocks
    
    def clean_translation_output(self, content: str) -> str:
        """清理翻译输出"""
        # 移除markdown代码块标记
        content = re.sub(r'```srt\n?|```\n?', '', content)
        
        # 移除HTML标签 - 这是关键修复
        content = re.sub(r'<[^>]+>', '', content)
        
        # 移除常见的HTML实体
        content = content.replace('&nbsp;', ' ')
        content = content.replace('&lt;', '<')
        content = content.replace('&gt;', '>')
        content = content.replace('&amp;', '&')
        content = content.replace('&quot;', '"')
        
        # 移除开头的解释性文字
        lines = content.split('\n')
        start_index = -1
        
        for i, line in enumerate(lines):
            if re.match(r'^\d+$', line.strip()):
                start_index = i
                break
        
        if start_index > 0:
            content = '\n'.join(lines[start_index:])
        
        # 最终清理
        content = re.sub(r'\*\*|\*', '', content)  # 移除星号
        content = re.sub(r'^\n+|\n+$', '', content)  # 移除首尾空行
        
        return content.strip()
    
    def parse_bilingual_srt(self, content: str) -> List[SubtitleBlock]:
        """解析双语SRT内容"""
        blocks = []
        subtitle_blocks = re.split(r'\n\s*\n', content.strip())
        
        for block in subtitle_blocks:
            if not block.strip():
                continue
                
            lines = block.strip().split('\n')
            if len(lines) < 3:  # 至少需要序号、时间、文本
                continue
                
            try:
                index = int(lines[0].strip())
                time_line = lines[1].strip()
                
                if '-->' not in time_line:
                    continue
                    
                start_time, end_time = time_line.split('-->')
                start_time = start_time.strip()
                end_time = end_time.strip()
                
                # 检查是否为双语字幕（4行）还是单语字幕（3行）
                if len(lines) >= 4:
                    # 双语字幕：原文在第3行，翻译在第4行
                    original_text = lines[2].strip()
                    translation = lines[3].strip()
                else:
                    # 单语字幕：需要翻译
                    original_text = lines[2].strip()
                    translation = ""
                
                blocks.append(SubtitleBlock(
                    index=index,
                    start_time=start_time,
                    end_time=end_time,
                    text=original_text,
                    translation=translation
                ))
                
            except (ValueError, IndexError) as e:
                print(f"解析双语字幕块时出错: {e}")
                continue
                
        return blocks
    
    def translate_subtitle_file(self, srt_content: str, source_lang: str = "英语", 
                              progress_callback=None) -> str:
        """翻译整个字幕文件"""
        print(f"开始翻译{source_lang}字幕...")
        
        # 解析原始字幕
        original_blocks = self.parse_srt(srt_content)
        print(f"解析到 {len(original_blocks)} 个字幕块")
        
        if not original_blocks:
            raise ValueError("未找到有效的字幕内容")
        
        # 分块处理
        all_translated_blocks = []
        total_chunks = (len(original_blocks) + self.chunk_size - 1) // self.chunk_size
        
        for i in range(0, len(original_blocks), self.chunk_size):
            chunk_blocks = original_blocks[i:i + self.chunk_size]
            chunk_num = i // self.chunk_size + 1
            
            print(f"正在处理第 {chunk_num}/{total_chunks} 个片段 ({len(chunk_blocks)} 条字幕)...")
            
            if progress_callback:
                progress = int((chunk_num - 1) / total_chunks * 100)
                progress_callback(progress, f"正在翻译第 {chunk_num}/{total_chunks} 个片段...")
            
            # 翻译当前块
            translated_chunk = self.translate_chunk(chunk_blocks, source_lang)
            all_translated_blocks.extend(translated_chunk)
            
            # 避免请求过于频繁
            if chunk_num < total_chunks:
                time.sleep(1)
        
        # 生成优化的双语SRT
        bilingual_srt = self.generate_optimized_bilingual_srt(all_translated_blocks)
        
        if progress_callback:
            progress_callback(100, "翻译完成！")
        
        print("翻译完成！")
        return bilingual_srt
    
    def generate_optimized_bilingual_srt(self, blocks: List[SubtitleBlock]) -> str:
        """生成优化的双语SRT格式"""
        result = []
        
        for block in blocks:
            # 序号
            result.append(str(block.index))
            
            # 时间戳
            result.append(f"{block.start_time} --> {block.end_time}")
            
            # 原文（较小字体）
            original_text = self.format_original_text(block.text)
            result.append(original_text)
            
            # 中文翻译（标准字体）
            if block.translation:
                translation = self.format_translation_text(block.translation)
                result.append(translation)
            
            # 空行分隔
            result.append("")
        
        return "\n".join(result)
    
    def format_original_text(self, text: str) -> str:
        """格式化原文（纯文本）"""
        # 返回纯文本，不使用HTML标签
        return text.strip()
    
    def format_translation_text(self, text: str) -> str:
        """格式化翻译文本（纯文本）"""
        # 返回纯文本，不使用HTML标签
        return text.strip()
    
    def check_ollama_connection(self) -> bool:
        """检查Ollama连接状态"""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def check_model_availability(self) -> bool:
        """检查模型是否可用"""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            if response.status_code == 200:
                models = response.json().get("models", [])
                return any(model.get("name", "").startswith(self.model_name) for model in models)
            return False
        except:
            return False


def main():
    """测试函数"""
    translator = SubtitleTranslator()
    
    # 检查连接
    if not translator.check_ollama_connection():
        print("❌ 无法连接到Ollama服务，请确保Ollama正在运行")
        return
    
    if not translator.check_model_availability():
        print(f"❌ 模型 {translator.model_name} 不可用，请先下载模型")
        print(f"运行: ollama pull {translator.model_name}")
        return
    
    print("✅ Ollama服务和模型检查通过")
    
    # 测试翻译
    test_srt = """1
00:00:01,000 --> 00:00:03,000
Hello world!

2
00:00:04,000 --> 00:00:06,000
This is a test subtitle."""
    
    try:
        result = translator.translate_subtitle_file(test_srt, "英语")
        print("\n翻译结果:")
        print(result)
    except Exception as e:
        print(f"翻译失败: {e}")


if __name__ == "__main__":
    main()
