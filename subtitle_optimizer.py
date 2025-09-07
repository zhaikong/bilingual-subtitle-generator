#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
字幕优化器 - 专门优化双语字幕的显示效果
解决字体大小、布局和观看体验问题
"""

import re
from typing import List, Dict, Optional
from dataclasses import dataclass
from enum import Enum


class SubtitleStyle(Enum):
    """字幕样式类型"""
    CINEMA = "cinema"          # 影院级样式
    STREAMING = "streaming"    # 流媒体样式
    COMPACT = "compact"        # 紧凑样式
    ELEGANT = "elegant"        # 优雅样式


@dataclass
class StyleConfig:
    """样式配置"""
    original_size: int = 14      # 原文字体大小
    translation_size: int = 18   # 翻译字体大小
    original_color: str = "#E0E0E0"    # 原文颜色（稍暗）
    translation_color: str = "#FFFFFF"  # 翻译颜色（纯白）
    line_spacing: float = 1.2    # 行间距
    max_chars_per_line: int = 35 # 每行最大字符数
    use_outline: bool = True     # 是否使用描边
    outline_color: str = "#000000" # 描边颜色
    outline_width: int = 2       # 描边宽度


class SubtitleOptimizer:
    """字幕优化器"""
    
    # 预定义样式配置
    STYLE_CONFIGS = {
        SubtitleStyle.CINEMA: StyleConfig(
            original_size=14,
            translation_size=18,
            original_color="#D0D0D0",
            translation_color="#FFFFFF",
            line_spacing=1.3,
            max_chars_per_line=32,
            use_outline=True,
            outline_width=2
        ),
        SubtitleStyle.STREAMING: StyleConfig(
            original_size=13,
            translation_size=17,
            original_color="#C8C8C8",
            translation_color="#FFFFFF",
            line_spacing=1.2,
            max_chars_per_line=35,
            use_outline=True,
            outline_width=1
        ),
        SubtitleStyle.COMPACT: StyleConfig(
            original_size=12,
            translation_size=16,
            original_color="#B8B8B8",
            translation_color="#FFFFFF",
            line_spacing=1.1,
            max_chars_per_line=38,
            use_outline=True,
            outline_width=1
        ),
        SubtitleStyle.ELEGANT: StyleConfig(
            original_size=15,
            translation_size=19,
            original_color="#E8E8E8",
            translation_color="#FFFFFF",
            line_spacing=1.4,
            max_chars_per_line=30,
            use_outline=True,
            outline_width=2
        )
    }
    
    def __init__(self, style: SubtitleStyle = SubtitleStyle.CINEMA):
        self.style = style
        self.config = self.STYLE_CONFIGS[style]
    
    def optimize_bilingual_srt(self, srt_content: str) -> str:
        """优化双语SRT字幕"""
        blocks = self._parse_bilingual_blocks(srt_content)
        optimized_blocks = []
        
        for block in blocks:
            optimized_block = self._optimize_block(block)
            optimized_blocks.append(optimized_block)
        
        return self._generate_optimized_srt(optimized_blocks)
    
    def _parse_bilingual_blocks(self, srt_content: str) -> List[Dict]:
        """解析双语字幕块"""
        blocks = []
        subtitle_blocks = re.split(r'\n\s*\n', srt_content.strip())
        
        for block in subtitle_blocks:
            if not block.strip():
                continue
                
            lines = [line.strip() for line in block.strip().split('\n') if line.strip()]
            
            if len(lines) < 3:
                continue
            
            try:
                # 解析基本信息
                index = int(lines[0])
                time_line = lines[1]
                
                if '-->' not in time_line:
                    continue
                
                start_time, end_time = time_line.split('-->')
                start_time = start_time.strip()
                end_time = end_time.strip()
                
                # 解析原文和翻译
                original_text = ""
                translation_text = ""
                
                # 检查是否已经是双语格式
                if len(lines) >= 4:
                    # 已经是双语格式
                    original_text = self._clean_text(lines[2])
                    translation_text = self._clean_text(lines[3])
                else:
                    # 单语格式，需要分离
                    text_content = '\n'.join(lines[2:])
                    original_text, translation_text = self._separate_bilingual_text(text_content)
                
                blocks.append({
                    'index': index,
                    'start_time': start_time,
                    'end_time': end_time,
                    'original': original_text,
                    'translation': translation_text
                })
                
            except (ValueError, IndexError) as e:
                print(f"解析字幕块时出错: {e}")
                continue
        
        return blocks
    
    def _clean_text(self, text: str) -> str:
        """清理文本中的HTML标签和格式"""
        # 移除现有的HTML标签
        text = re.sub(r'<[^>]+>', '', text)
        # 移除多余的空白
        text = re.sub(r'\s+', ' ', text).strip()
        return text
    
    def _separate_bilingual_text(self, text: str) -> tuple:
        """分离混合的双语文本"""
        lines = text.split('\n')
        
        if len(lines) >= 2:
            # 假设第一行是原文，第二行是翻译
            return self._clean_text(lines[0]), self._clean_text(lines[1])
        else:
            # 尝试通过语言特征分离
            return self._smart_separate_text(text)
    
    def _smart_separate_text(self, text: str) -> tuple:
        """智能分离双语文本"""
        # 简单的启发式方法：中文字符通常是翻译
        chinese_chars = re.findall(r'[\u4e00-\u9fff]', text)
        
        if chinese_chars:
            # 包含中文，尝试分离
            sentences = re.split(r'[.!?。！？]', text)
            original_parts = []
            translation_parts = []
            
            for sentence in sentences:
                sentence = sentence.strip()
                if not sentence:
                    continue
                    
                if re.search(r'[\u4e00-\u9fff]', sentence):
                    translation_parts.append(sentence)
                else:
                    original_parts.append(sentence)
            
            original = '. '.join(original_parts).strip()
            translation = '。'.join(translation_parts).strip()
            
            return original, translation
        else:
            # 没有中文，可能是纯原文
            return text, ""
    
    def _optimize_block(self, block: Dict) -> Dict:
        """优化单个字幕块"""
        # 优化原文
        optimized_original = self._format_original_text(block['original'])
        
        # 优化翻译
        optimized_translation = self._format_translation_text(block['translation'])
        
        return {
            'index': block['index'],
            'start_time': block['start_time'],
            'end_time': block['end_time'],
            'original': optimized_original,
            'translation': optimized_translation
        }
    
    def _format_original_text(self, text: str) -> str:
        """格式化原文（纯文本）"""
        if not text:
            return ""
        
        # 控制行长度
        text = self._wrap_text(text, self.config.max_chars_per_line)
        
        # 返回纯文本，不使用HTML标签
        return text
    
    def _format_translation_text(self, text: str) -> str:
        """格式化翻译文本（纯文本）"""
        if not text:
            return ""
        
        # 控制行长度（中文字符计算）
        text = self._wrap_chinese_text(text, self.config.max_chars_per_line - 5)
        
        # 返回纯文本，不使用HTML标签
        return text
    
    def _wrap_text(self, text: str, max_chars: int) -> str:
        """英文文本换行"""
        if len(text) <= max_chars:
            return text
        
        words = text.split()
        lines = []
        current_line = []
        current_length = 0
        
        for word in words:
            if current_length + len(word) + len(current_line) <= max_chars:
                current_line.append(word)
                current_length += len(word)
            else:
                if current_line:
                    lines.append(' '.join(current_line))
                current_line = [word]
                current_length = len(word)
        
        if current_line:
            lines.append(' '.join(current_line))
        
        return '\n'.join(lines)
    
    def _wrap_chinese_text(self, text: str, max_chars: int) -> str:
        """中文文本换行"""
        if len(text) <= max_chars:
            return text
        
        # 中文文本按字符数换行
        lines = []
        current_line = ""
        
        for char in text:
            if len(current_line) < max_chars:
                current_line += char
            else:
                lines.append(current_line)
                current_line = char
        
        if current_line:
            lines.append(current_line)
        
        return '\n'.join(lines)
    
    def _generate_optimized_srt(self, blocks: List[Dict]) -> str:
        """生成优化后的SRT"""
        result = []
        
        for block in blocks:
            # 序号
            result.append(str(block['index']))
            
            # 时间戳
            result.append(f"{block['start_time']} --> {block['end_time']}")
            
            # 原文（如果存在）
            if block['original']:
                result.append(block['original'])
            
            # 翻译（如果存在）
            if block['translation']:
                result.append(block['translation'])
            
            # 空行分隔
            result.append("")
        
        return "\n".join(result)
    
    def create_style_preview(self) -> str:
        """创建样式预览"""
        sample_block = {
            'index': 1,
            'start_time': '00:00:01,000',
            'end_time': '00:00:03,000',
            'original': 'Hello, this is a sample subtitle for preview.',
            'translation': '你好，这是一个用于预览的示例字幕。'
        }
        
        optimized_block = self._optimize_block(sample_block)
        return self._generate_optimized_srt([optimized_block])
    
    def get_style_info(self) -> Dict:
        """获取当前样式信息"""
        return {
            'name': self.style.value,
            'original_size': self.config.original_size,
            'translation_size': self.config.translation_size,
            'original_color': self.config.original_color,
            'translation_color': self.config.translation_color,
            'max_chars_per_line': self.config.max_chars_per_line,
            'use_outline': self.config.use_outline
        }


def create_custom_optimizer(original_size: int = 14, translation_size: int = 18,
                          original_color: str = "#D0D0D0", translation_color: str = "#FFFFFF",
                          max_chars: int = 32) -> SubtitleOptimizer:
    """创建自定义样式的优化器"""
    custom_config = StyleConfig(
        original_size=original_size,
        translation_size=translation_size,
        original_color=original_color,
        translation_color=translation_color,
        max_chars_per_line=max_chars
    )
    
    optimizer = SubtitleOptimizer()
    optimizer.config = custom_config
    return optimizer


def main():
    """测试函数"""
    # 测试样本
    test_srt = """1
00:00:01,000 --> 00:00:03,000
<font size="14">Look, she's hot with her.</font>
<font size="18" color="#FFFFFF">看，她和她在一起真火辣。</font>

2
00:00:04,000 --> 00:00:06,000
<font size="14">Yes.</font>
<font size="18" color="#FFFFFF">是的。</font>"""
    
    print("测试不同样式的字幕优化效果：\n")
    
    for style in SubtitleStyle:
        print(f"=== {style.value.upper()} 样式 ===")
        optimizer = SubtitleOptimizer(style)
        
        # 显示样式信息
        info = optimizer.get_style_info()
        print(f"原文大小: {info['original_size']}, 翻译大小: {info['translation_size']}")
        print(f"每行最大字符: {info['max_chars_per_line']}")
        
        # 优化字幕
        optimized = optimizer.optimize_bilingual_srt(test_srt)
        print("优化结果:")
        print(optimized[:200] + "...\n")


if __name__ == "__main__":
    main()
