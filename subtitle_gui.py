#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
双语字幕生成器 - 专业版界面
Professional Cinema-Grade Subtitle Generator
基于20年PyQt6设计经验，为影院级翻译工具打造的专业界面
"""

import utils.net
import utils.clients
import utils.http_session
import utils.transport
import utils.session
import sys
import os
import json
from pathlib import Path
from typing import Optional, Dict, Any
import requests
import threading
import time

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTextEdit, QComboBox, QProgressBar,
    QFileDialog, QMessageBox, QFrame, QSplitter, QGroupBox,
    QScrollArea, QTabWidget, QSlider, QSpinBox, QCheckBox
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QPropertyAnimation,
    QEasingCurve, QRect, QSize, pyqtProperty
)
from PyQt6.QtGui import (
    QFont, QPixmap, QPalette, QColor, QLinearGradient,
    QBrush, QPainter, QPen, QIcon, QAction, QDragEnterEvent,
    QDropEvent, QTextCursor
)

from subtitle_translator import SubtitleTranslator
from subtitle_optimizer import SubtitleOptimizer, SubtitleStyle


class AnimatedButton(QPushButton):
    """带动画效果的按钮"""
    
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setMinimumHeight(32)
        self.setFont(QFont("SF Pro Display", 11, QFont.Weight.Medium))
        
        # 动画属性
        self._animation = QPropertyAnimation(self, b"geometry")
        self._animation.setDuration(200)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
        self.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #007AFF, stop:1 #0051D5);
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
                letter-spacing: 0.3px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #0056CC, stop:1 #003A9B);
            }
            QPushButton:pressed {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #004999, stop:1 #002F7A);
            }
            QPushButton:disabled {
                background: #E5E5EA;
                color: #8E8E93;
                border: none;
            }
        """)
    
    def enterEvent(self, event):
        """鼠标进入时的动画"""
        self.animate_scale(1.05)
        super().enterEvent(event)
    
    def leaveEvent(self, event):
        """鼠标离开时的动画"""
        self.animate_scale(1.0)
        super().leaveEvent(event)
    
    def animate_scale(self, scale: float):
        """缩放动画"""
        current_rect = self.geometry()
        center = current_rect.center()
        
        new_width = int(current_rect.width() * scale)
        new_height = int(current_rect.height() * scale)
        
        new_rect = QRect(0, 0, new_width, new_height)
        new_rect.moveCenter(center)
        
        self._animation.setStartValue(current_rect)
        self._animation.setEndValue(new_rect)
        self._animation.start()


class ProgressIndicator(QWidget):
    """自定义进度指示器"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(280, 8)
        self._progress = 0
        self._animation = QPropertyAnimation(self, b"progress")
        self._animation.setDuration(400)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        
    @pyqtProperty(int)
    def progress(self):
        return self._progress
    
    @progress.setter
    def progress(self, value):
        self._progress = value
        self.update()
    
    def setProgress(self, value: int):
        """设置进度值"""
        self._animation.setStartValue(self._progress)
        self._animation.setEndValue(value)
        self._animation.start()
    
    def paintEvent(self, event):
        """绘制进度条"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # 背景
        painter.setBrush(QBrush(QColor(255, 255, 255, 100)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(self.rect(), 4, 4)
        
        # 进度
        if self._progress > 0:
            progress_width = int(self.width() * self._progress / 100)
            progress_rect = QRect(0, 0, progress_width, self.height())
            
            gradient = QLinearGradient(0, 0, progress_width, 0)
            gradient.setColorAt(0, QColor(0, 122, 255, 200))
            gradient.setColorAt(0.5, QColor(52, 199, 89, 200))
            gradient.setColorAt(1, QColor(0, 199, 190, 200))
            
            painter.setBrush(QBrush(gradient))
            painter.drawRoundedRect(progress_rect, 4, 4)


class TranslationWorker(QThread):
    """翻译工作线程"""
    
    progress_updated = pyqtSignal(int, str)
    translation_completed = pyqtSignal(str)
    translation_failed = pyqtSignal(str)
    
    def __init__(self, srt_content: str, source_language: str):
        super().__init__()
        self.srt_content = srt_content
        self.source_language = source_language
        self.translator = SubtitleTranslator()
    
    def run(self):
        """执行翻译"""
        try:
            def progress_callback(progress: int, message: str):
                self.progress_updated.emit(progress, message)
            
            result = self.translator.translate_subtitle_file(
                self.srt_content,
                self.source_language,
                progress_callback
            )
            
            self.translation_completed.emit(result)
            
        except Exception as e:
            self.translation_failed.emit(str(e))


class SubtitleGeneratorGUI(QMainWindow):
    """双语字幕生成器主界面"""
    
    def __init__(self):
        super().__init__()
        self.translator = SubtitleTranslator()
        self.optimizer = SubtitleOptimizer()
        self.current_srt_content = ""
        self.current_result = ""
        
        self.init_ui()
        self.setup_animations()
        self.check_dependencies()
    
    def init_ui(self):
        """初始化专业界面"""
        self.setWindowTitle("双语字幕生成器 Pro - Cinema Grade Translation")
        
        # 获取屏幕尺寸并设置为50%
        screen = QApplication.primaryScreen().geometry()
        width = int(screen.width() * 0.6)
        height = int(screen.height() * 0.6)
        self.resize(width, height)
        
        # 设置最小尺寸
        self.setMinimumSize(900, 650)
        self.setAcceptDrops(True)
        
        # 设置专业主题风格
        self.setStyleSheet("""
            QMainWindow {
                background: #F5F5F7;
            }
            QWidget {
                font-family: "SF Pro Display", "PingFang SC", "Helvetica Neue", Arial, sans-serif;
                color: #1D1D1F;
            }
            QGroupBox {
                font-size: 12px;
                font-weight: 600;
                color: #1D1D1F;
                border: 1px solid #E0E0E0;
                border-radius: 6px;
                margin: 2px;
                padding-top: 14px;
                background: white;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 6px 0 6px;
                background: white;
                color: #1D1D1F;
                font-weight: 600;
                font-size: 11px;
            }
            QTextEdit {
                border: 1px solid rgba(120, 120, 128, 0.16);
                border-radius: 6px;
                padding: 8px;
                font-size: 11px;
                line-height: 1.4;
                background: white;
                selection-background-color: rgba(0, 122, 255, 0.3);
                font-family: "SF Mono", "Monaco", "Consolas", monospace;
            }
            QTextEdit:focus {
                border: 2px solid #007AFF;
                background: white;
            }
            QComboBox {
                border: 1px solid rgba(120, 120, 128, 0.16);
                border-radius: 4px;
                padding: 6px 8px;
                font-size: 11px;
                background: white;
                min-height: 16px;
            }
            QComboBox:focus {
                border: 2px solid #007AFF;
                background: white;
            }
            QComboBox::drop-down {
                border: none;
                width: 30px;
                border-radius: 8px;
            }
            QComboBox::down-arrow {
                image: none;
                border-left: 6px solid transparent;
                border-right: 6px solid transparent;
                border-top: 6px solid rgba(0, 122, 255, 0.8);
                margin-right: 8px;
            }
            QComboBox QAbstractItemView {
                border: 1px solid rgba(255, 255, 255, 0.4);
                border-radius: 12px;
                background: rgba(255, 255, 255, 0.95);
                selection-background-color: rgba(0, 122, 255, 0.2);
                padding: 8px;
            }
            QSpinBox {
                border: 1px solid rgba(255, 255, 255, 0.4);
                border-radius: 8px;
                padding: 6px 10px;
                font-size: 12px;
                background: rgba(255, 255, 255, 0.8);
                min-width: 50px;
            }
            QSpinBox:focus {
                border: 2px solid rgba(0, 122, 255, 0.6);
                background: rgba(255, 255, 255, 0.95);
            }
            QLabel {
                color: #1D1D1F;
                font-weight: 500;
                font-size: 12px;
            }
        """)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QHBoxLayout(central_widget)
        main_layout.setSpacing(10)
        main_layout.setContentsMargins(8, 8, 8, 8)
        
        # 左侧面板 - 添加滚动区域
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        left_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        left_scroll.setMinimumWidth(350)
        left_scroll.setMaximumWidth(450)
        left_scroll.setStyleSheet("""
            QScrollArea {
                border: none;
                background: transparent;
            }
            QScrollBar:vertical {
                background: rgba(255, 255, 255, 0.3);
                width: 8px;
                border-radius: 4px;
                margin: 0;
            }
            QScrollBar::handle:vertical {
                background: rgba(0, 122, 255, 0.6);
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background: rgba(0, 122, 255, 0.8);
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
                background: transparent;
            }
        """)
        
        left_panel = self.create_left_panel()
        left_scroll.setWidget(left_panel)
        main_layout.addWidget(left_scroll, 3)
        
        # 右侧面板
        right_panel = self.create_right_panel()
        main_layout.addWidget(right_panel, 4)
        
        # 状态栏
        self.statusBar().showMessage("就绪 - 请选择SRT文件开始翻译")
        self.statusBar().setStyleSheet("""
            QStatusBar {
                background: rgba(255, 255, 255, 0.6);
                color: #6E6E73;
                border-top: 1px solid rgba(255, 255, 255, 0.3);
                font-size: 13px;
                font-weight: 500;
                padding: 8px 20px;
            }
        """)
    
    def create_left_panel(self) -> QWidget:
        """创建左侧控制面板"""
        panel = QWidget()
        panel.setMinimumWidth(350)
        panel.setMaximumWidth(450)
        layout = QVBoxLayout(panel)
        layout.setSpacing(8)
        layout.setContentsMargins(6, 6, 6, 6)
        
        # 文件上传区域
        upload_group = QGroupBox("文件上传")
        upload_layout = QVBoxLayout(upload_group)
        upload_layout.setSpacing(6)
        upload_layout.setContentsMargins(8, 10, 8, 8)
        
        # 拖放区域
        self.drop_area = QLabel("拖拽SRT文件到这里\n或点击选择文件")
        self.drop_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.drop_area.setMinimumHeight(60)
        self.drop_area.setStyleSheet("""
            QLabel {
                border: 2px dashed rgba(0, 122, 255, 0.5);
                border-radius: 8px;
                background: rgba(255, 255, 255, 0.9);
                color: #007AFF;
                font-size: 12px;
                font-weight: 500;
                padding: 10px;
            }
        """)
        upload_layout.addWidget(self.drop_area)
        
        # 选择文件按钮
        self.select_file_btn = AnimatedButton("选择SRT文件")
        self.select_file_btn.clicked.connect(self.select_file)
        upload_layout.addWidget(self.select_file_btn)
        
        layout.addWidget(upload_group)
        
        # 语言设置
        lang_group = QGroupBox("语言设置")
        lang_layout = QVBoxLayout(lang_group)
        lang_layout.setSpacing(6)
        lang_layout.setContentsMargins(8, 10, 8, 8)
        
        lang_layout.addWidget(QLabel("源语言:"))
        self.source_lang_combo = QComboBox()
        self.source_lang_combo.addItems(["英语", "日语", "韩语"])
        lang_layout.addWidget(self.source_lang_combo)
        
        layout.addWidget(lang_group)
        
        # 样式设置
        style_group = QGroupBox("字幕样式")
        style_layout = QVBoxLayout(style_group)
        style_layout.setSpacing(6)
        style_layout.setContentsMargins(8, 10, 8, 8)
        
        style_layout.addWidget(QLabel("预设样式:"))
        self.style_combo = QComboBox()
        self.style_combo.addItems(["影院级", "流媒体", "紧凑型", "优雅型"])
        self.style_combo.currentTextChanged.connect(self.on_style_changed)
        style_layout.addWidget(self.style_combo)
        
        # 字体大小调节
        size_layout = QHBoxLayout()
        size_layout.addWidget(QLabel("原文大小:"))
        self.original_size_spin = QSpinBox()
        self.original_size_spin.setRange(10, 24)
        self.original_size_spin.setValue(14)
        size_layout.addWidget(self.original_size_spin)
        
        size_layout.addWidget(QLabel("翻译大小:"))
        self.translation_size_spin = QSpinBox()
        self.translation_size_spin.setRange(12, 28)
        self.translation_size_spin.setValue(18)
        size_layout.addWidget(self.translation_size_spin)
        
        style_layout.addLayout(size_layout)
        
        layout.addWidget(style_group)
        
        # 翻译控制
        control_group = QGroupBox("翻译控制")
        control_layout = QVBoxLayout(control_group)
        control_layout.setSpacing(6)
        control_layout.setContentsMargins(8, 10, 8, 8)
        
        # 进度指示器
        self.progress_indicator = ProgressIndicator()
        control_layout.addWidget(self.progress_indicator)
        
        self.progress_label = QLabel("等待开始...")
        self.progress_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_label.setStyleSheet("color: #8E8E93; font-size: 12px;")
        control_layout.addWidget(self.progress_label)
        
        # 翻译按钮
        self.translate_btn = AnimatedButton("开始翻译")
        self.translate_btn.clicked.connect(self.start_translation)
        self.translate_btn.setEnabled(False)
        control_layout.addWidget(self.translate_btn)
        
        layout.addWidget(control_group)
        
        # 导出控制
        export_group = QGroupBox("导出选项")
        export_layout = QVBoxLayout(export_group)
        export_layout.setSpacing(12)
        export_layout.setContentsMargins(12, 15, 12, 12)
        
        self.save_btn = AnimatedButton("保存SRT文件")
        self.save_btn.clicked.connect(self.save_file)
        self.save_btn.setEnabled(False)
        export_layout.addWidget(self.save_btn)
        
        self.copy_btn = AnimatedButton("复制到剪贴板")
        self.copy_btn.clicked.connect(self.copy_to_clipboard)
        self.copy_btn.setEnabled(False)
        export_layout.addWidget(self.copy_btn)
        
        layout.addWidget(export_group)
        
        layout.addStretch()
        return panel
    
    def create_right_panel(self) -> QWidget:
        """创建右侧预览面板"""
        panel = QWidget()
        panel.setMinimumWidth(400)
        layout = QVBoxLayout(panel)
        
        # 标签页
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid rgba(255, 255, 255, 0.4);
                border-radius: 20px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(255, 255, 255, 0.9),
                    stop:1 rgba(255, 255, 255, 0.7));
                margin-top: 15px;
            }
            QTabBar::tab {
                background: rgba(255, 255, 255, 0.6);
                padding: 10px 20px;
                margin-right: 5px;
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
                font-size: 13px;
                font-weight: 600;
                color: #6E6E73;
                border: 1px solid rgba(255, 255, 255, 0.3);
            }
            QTabBar::tab:selected {
                background: rgba(0, 122, 255, 0.1);
                color: #007AFF;
                border: 1px solid rgba(0, 122, 255, 0.3);
            }
            QTabBar::tab:hover {
                background: rgba(0, 122, 255, 0.05);
                color: #007AFF;
            }
        """)
        
        # 原文预览
        self.original_preview = QTextEdit()
        self.original_preview.setPlaceholderText("原始SRT内容将在这里显示...")
        self.original_preview.setReadOnly(True)
        self.tab_widget.addTab(self.original_preview, "原文预览")
        
        # 翻译结果
        self.result_preview = QTextEdit()
        self.result_preview.setPlaceholderText("双语翻译结果将在这里显示...")
        self.result_preview.setReadOnly(True)
        self.tab_widget.addTab(self.result_preview, "翻译结果")
        
        layout.addWidget(self.tab_widget)
        
        return panel
    
    def setup_animations(self):
        """设置动画效果"""
        # 淡入动画
        self.fade_animation = QPropertyAnimation(self, b"windowOpacity")
        self.fade_animation.setDuration(500)
        self.fade_animation.setStartValue(0)
        self.fade_animation.setEndValue(1)
        self.fade_animation.start()
    
    def check_dependencies(self):
        """检查依赖项"""
        QTimer.singleShot(1000, self._check_ollama_status)
    
    def _check_ollama_status(self):
        """检查Ollama状态"""
        if not self.translator.check_ollama_connection():
            QMessageBox.warning(
                self, "服务检查",
                "无法连接到Ollama服务。\n请确保Ollama正在运行并监听端口11434。"
            )
            return
        
        if not self.translator.check_model_availability():
            QMessageBox.warning(
                self, "模型检查",
                f"模型 {self.translator.model_name} 不可用。\n"
                f"请运行: ollama pull {self.translator.model_name}"
            )
            return
        
        self.statusBar().showMessage("✅ Ollama服务和模型检查通过")
    
    def dragEnterEvent(self, event: QDragEnterEvent):
        """拖拽进入事件"""
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls and urls[0].toLocalFile().endswith('.srt'):
                event.acceptProposedAction()
                self.drop_area.setStyleSheet("""
                    QLabel {
                        border: 3px dashed rgba(0, 122, 255, 0.8);
                        border-radius: 20px;
                        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                            stop:0 rgba(0, 122, 255, 0.15),
                            stop:1 rgba(0, 122, 255, 0.05));
                        color: #007AFF;
                        font-size: 18px;
                        font-weight: 700;
                    }
                """)
    
    def dragLeaveEvent(self, event):
        """拖拽离开事件"""
        self.drop_area.setStyleSheet("""
            QLabel {
                border: 2px dashed rgba(0, 122, 255, 0.4);
                border-radius: 20px;
                background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
                    stop:0 rgba(255, 255, 255, 0.8),
                    stop:1 rgba(248, 248, 250, 0.8));
                color: #007AFF;
                font-size: 18px;
                font-weight: 600;
            }
        """)
    
    def dropEvent(self, event: QDropEvent):
        """拖拽放下事件"""
        urls = event.mimeData().urls()
        if urls:
            file_path = urls[0].toLocalFile()
            if file_path.endswith('.srt'):
                self.load_srt_file(file_path)
        
        self.dragLeaveEvent(event)
    
    def select_file(self):
        """选择文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择SRT字幕文件", "", "SRT文件 (*.srt)"
        )
        if file_path:
            self.load_srt_file(file_path)
    
    def load_srt_file(self, file_path: str):
        """加载SRT文件"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            self.current_srt_content = content
            self.original_preview.setPlainText(content)
            
            # 更新界面状态
            self.drop_area.setText(f"已加载: {Path(file_path).name}")
            self.translate_btn.setEnabled(True)
            self.statusBar().showMessage(f"已加载文件: {Path(file_path).name}")
            
        except Exception as e:
            QMessageBox.critical(self, "文件加载失败", f"无法加载文件: {str(e)}")
    
    def on_style_changed(self, style_name: str):
        """样式改变事件"""
        style_map = {
            "影院级": SubtitleStyle.CINEMA,
            "流媒体": SubtitleStyle.STREAMING,
            "紧凑型": SubtitleStyle.COMPACT,
            "优雅型": SubtitleStyle.ELEGANT
        }
        
        if style_name in style_map:
            self.optimizer = SubtitleOptimizer(style_map[style_name])
            config = self.optimizer.config
            
            # 更新界面控件
            self.original_size_spin.setValue(config.original_size)
            self.translation_size_spin.setValue(config.translation_size)
    
    def start_translation(self):
        """开始翻译"""
        if not self.current_srt_content:
            QMessageBox.warning(self, "警告", "请先选择SRT文件")
            return
        
        # 获取源语言
        lang_map = {"英语": "英语", "日语": "日语", "韩语": "韩语"}
        source_lang = lang_map[self.source_lang_combo.currentText()]
        
        # 禁用控件
        self.translate_btn.setEnabled(False)
        self.translate_btn.setText("翻译中...")
        
        # 启动翻译线程
        self.translation_worker = TranslationWorker(self.current_srt_content, source_lang)
        self.translation_worker.progress_updated.connect(self.on_progress_updated)
        self.translation_worker.translation_completed.connect(self.on_translation_completed)
        self.translation_worker.translation_failed.connect(self.on_translation_failed)
        self.translation_worker.start()
    
    def on_progress_updated(self, progress: int, message: str):
        """更新进度"""
        self.progress_indicator.setProgress(progress)
        self.progress_label.setText(message)
        self.statusBar().showMessage(f"翻译进度: {progress}% - {message}")
    
    def on_translation_completed(self, result: str):
        """翻译完成"""
        self.current_result = result
        
        # 应用样式优化
        optimized_result = self.optimizer.optimize_bilingual_srt(result)
        self.result_preview.setPlainText(optimized_result)
        
        # 切换到结果标签页
        self.tab_widget.setCurrentIndex(1)
        
        # 恢复界面状态
        self.translate_btn.setEnabled(True)
        self.translate_btn.setText("开始翻译")
        self.save_btn.setEnabled(True)
        self.copy_btn.setEnabled(True)
        
        self.progress_indicator.setProgress(100)
        self.progress_label.setText("翻译完成！")
        self.statusBar().showMessage("✅ 翻译完成")
        
        QMessageBox.information(self, "翻译完成", "双语字幕翻译已完成！")
    
    def on_translation_failed(self, error: str):
        """翻译失败"""
        self.translate_btn.setEnabled(True)
        self.translate_btn.setText("开始翻译")
        
        self.progress_indicator.setProgress(0)
        self.progress_label.setText("翻译失败")
        self.statusBar().showMessage("❌ 翻译失败")
        
        QMessageBox.critical(self, "翻译失败", f"翻译过程中出现错误:\n{error}")
    
    def save_file(self):
        """保存文件"""
        if not self.current_result:
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存双语字幕文件", "bilingual_subtitle.srt", "SRT文件 (*.srt)"
        )
        
        if file_path:
            try:
                # 应用当前样式设置
                optimized_result = self.optimizer.optimize_bilingual_srt(self.current_result)
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(optimized_result)
                
                QMessageBox.information(self, "保存成功", f"文件已保存到:\n{file_path}")
                self.statusBar().showMessage(f"文件已保存: {Path(file_path).name}")
                
            except Exception as e:
                QMessageBox.critical(self, "保存失败", f"无法保存文件: {str(e)}")
    
    def copy_to_clipboard(self):
        """复制到剪贴板"""
        if not self.current_result:
            return
        
        optimized_result = self.optimizer.optimize_bilingual_srt(self.current_result)
        clipboard = QApplication.clipboard()
        clipboard.setText(optimized_result)
        
        self.statusBar().showMessage("✅ 已复制到剪贴板")
        QMessageBox.information(self, "复制成功", "双语字幕已复制到剪贴板")


def main():
    """主函数"""
    app = QApplication(sys.argv)
    
    # 设置应用信息
    app.setApplicationName("双语字幕生成器")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("SubtitleGenerator")
    
    # 设置应用图标（如果有的话）
    # app.setWindowIcon(QIcon("icon.png"))
    
    # 创建主窗口
    window = SubtitleGeneratorGUI()
    window.show()
    
    # 运行应用
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

