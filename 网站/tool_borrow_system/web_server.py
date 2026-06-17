import sys
import serial
import serial.tools.list_ports
from collections import deque
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QPushButton, QTextEdit, 
                             QComboBox, QGroupBox, QGridLayout, QTableWidget,
                             QTableWidgetItem, QHeaderView, QAbstractItemView,
                             QCheckBox)
from PyQt5.QtCore import QThread, pyqtSignal, Qt, QTimer, QDateTime
from PyQt5.QtGui import QFont, QColor, QLinearGradient

# ------------------- 全局样式配置（Qt兼容版） -------------------
class StyleConfig:
    # 配色方案
    PRIMARY_COLOR = "#2563EB"       # 主色调-深蓝
    SUCCESS_COLOR = "#10B981"       # 成功色-绿
    DANGER_COLOR = "#EF4444"        # 危险色-红
    WARNING_COLOR = "#F59E0B"       # 警告色-橙
    BACKGROUND_COLOR = "#F8FAFC"    # 背景色-浅灰
    CARD_COLOR = "#FFFFFF"          # 卡片底色-白
    TEXT_PRIMARY = "#1E293B"        # 主要文本色
    TEXT_SECONDARY = "#64748B"      # 次要文本色
    BORDER_COLOR = "#E2E8F0"        # 边框色
    
    # 字体配置
    FONT_MAIN = "Microsoft YaHei"
    FONT_SIZE_SMALL = 20
    FONT_SIZE_NORMAL = 20
    FONT_SIZE_LARGE = 22
    FONT_SIZE_XLARGE = 24
    
    # 样式表（移除box-shadow，改用Qt支持的属性）
    GROUP_BOX_STYLE = f"""
        QGroupBox {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_LARGE}px;
            font-weight: bold;
            color: {PRIMARY_COLOR};
            border: 2px solid {BORDER_COLOR};
            border-radius: 12px;
            margin-top: 20px;
            padding-top: 15px;
            background-color: {CARD_COLOR};
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 15px;
            padding: 0 10px 0 10px;
        }}
    """
    
    BUTTON_DEFAULT_STYLE = f"""
        QPushButton {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_NORMAL}px;
            font-weight: 500;
            background-color: {PRIMARY_COLOR};
            color: white;
            border: none;
            border-radius: 8px;
            padding: 8px 16px;
            margin: 4px;
        }}
        QPushButton:hover {{
            background-color: #1D4ED8;
        }}
        QPushButton:pressed {{
            background-color: #1E40AF;
        }}
        QPushButton:disabled {{
            background-color: {TEXT_SECONDARY};
            color: {CARD_COLOR};
        }}
    """
    
    BUTTON_SUCCESS_STYLE = f"""
        QPushButton {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_NORMAL}px;
            font-weight: 500;
            background-color: {SUCCESS_COLOR};
            color: white;
            border: none;
            border-radius: 8px;
            padding: 8px 16px;
            margin: 4px;
        }}
        QPushButton:hover {{
            background-color: #059669;
        }}
        QPushButton:pressed {{
            background-color: #047857;
        }}
    """
    
    BUTTON_DANGER_STYLE = f"""
        QPushButton {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_NORMAL}px;
            font-weight: 500;
            background-color: {DANGER_COLOR};
            color: white;
            border: none;
            border-radius: 8px;
            padding: 8px 16px;
            margin: 4px;
        }}
        QPushButton:hover {{
            background-color: #DC2626;
        }}
        QPushButton:pressed {{
            background-color: #B91C1C;
        }}
    """
    
    BUTTON_WARNING_STYLE = f"""
        QPushButton {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_NORMAL}px;
            font-weight: 500;
            background-color: {WARNING_COLOR};
            color: white;
            border: none;
            border-radius: 8px;
            padding: 8px 16px;
            margin: 4px;
        }}
        QPushButton:hover {{
            background-color: #D97706;
        }}
        QPushButton:pressed {{
            background-color: #B45309;
        }}
    """
    
    COMBOBOX_STYLE = f"""
        QComboBox {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_NORMAL}px;
            border: 1px solid {BORDER_COLOR};
            border-radius: 8px;
            padding: 6px 12px;
            background-color: {CARD_COLOR};
            color: {TEXT_PRIMARY};
            min-width: 200px;
        }}
        QComboBox::drop-down {{
            border: none;
        }}
        QComboBox QAbstractItemView {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_NORMAL}px;
            border: 1px solid {BORDER_COLOR};
            border-radius: 8px;
            selection-background-color: {PRIMARY_COLOR};
            selection-color: white;
            padding: 4px;
        }}
    """
    
    # 工具标签样式（移除box-shadow）
    LABEL_TOOL_EXIST = f"""
        QLabel {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_LARGE}px;
            font-weight: bold;
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                                       stop:0 {SUCCESS_COLOR}, stop:1 #059669);
            color: white;
            border: 2px solid #047857;
            border-radius: 12px;
            padding: 15px;
            margin: 8px;
            min-height: 70px;
            max-height: 70px;
            min-width: 200px;
        }}
    """
    
    LABEL_TOOL_MISSING = f"""
        QLabel {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_LARGE}px;
            font-weight: bold;
            background: qlineargradient(x1:0, y1:0, x2:0, y2:1, 
                                       stop:0 {DANGER_COLOR}, stop:1 #DC2626);
            color: white;
            border: 2px solid #B91C1C;
            border-radius: 12px;
            padding: 15px;
            margin: 8px;
            min-height: 70px;
            max-height: 70px;
            min-width: 200px;
        }}
    """
    
    TEXT_EDIT_STYLE = f"""
        QTextEdit {{
            font-family: Consolas, {FONT_MAIN};
            font-size: {FONT_SIZE_SMALL}px;
            border: 1px solid {BORDER_COLOR};
            border-radius: 8px;
            padding: 10px;
            background-color: {CARD_COLOR};
            color: {TEXT_PRIMARY};
            selection-background-color: #DBEAFE;
            selection-color: {PRIMARY_COLOR};
        }}
    """
    
    # 时钟标签样式
    CLOCK_LABEL_STYLE = f"""
        QLabel {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_XLARGE}px;
            font-weight: bold;
            color: {PRIMARY_COLOR};
            background-color: {CARD_COLOR};
            border: 1px solid {BORDER_COLOR};
            border-radius: 8px;
            padding: 8px 16px;
            margin: 4px;
        }}
    """
    
    # 表格样式
    TABLE_STYLE = f"""
        QTableWidget {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_NORMAL}px;
            border: 1px solid {BORDER_COLOR};
            border-radius: 8px;
            background-color: {CARD_COLOR};
            gridline-color: {BORDER_COLOR};
        }}
        QTableWidget::item {{
            padding: 8px;
            color: {TEXT_PRIMARY};
        }}
        QTableWidget::item:selected {{
            background-color: #DBEAFE;
            color: {PRIMARY_COLOR};
        }}
        QHeaderView::section {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_NORMAL}px;
            font-weight: bold;
            background-color: #EFF6FF;
            color: {PRIMARY_COLOR};
            border: none;
            border-bottom: 1px solid {BORDER_COLOR};
            border-right: 1px solid {BORDER_COLOR};
            padding: 8px;
        }}
        QHeaderView::section:last {{
            border-right: none;
        }}
    """
    
    # 统计标签样式
    STATS_LABEL_STYLE = f"""
        QLabel {{
            font-family: {FONT_MAIN};
            font-size: {FONT_SIZE_NORMAL}px;
            color: {TEXT_PRIMARY};
            background-color: {CARD_COLOR};
            border: 1px solid {BORDER_COLOR};
            border-radius: 8px;
            padding: 8px 16px;
            margin: 4px;
        }}
    """

# ------------------- 核心配置（强制匹配Maix/ESP32实际数据包） -------------------
TOOL_MAP = {
    0: "钢卷尺", 1: "内六角扳手", 2: "电工胶带", 3: "钢丝钳",
    4: "一字螺丝刀", 5: "十字螺丝刀", 6: "羊角锤", 7: "测电笔"
}
TOOL_NAMES = [TOOL_MAP[i] for i in range(8)]
TOOL_COUNT = 8

# 协议字段
HDR1 = 0xAA          # 帧头1
HDR2 = 0x55          # 帧头2
CMD_TOOL_LIST = 0x50 # 命令字
EOT = 0x0D           # 结束符
CMD_SPEAK = 0x60     # 播报指令命令字

# 历史记录配置
MAX_HISTORY = 10     # 最大历史记录条数

# ------------------- 工具统计数据类（新增近10次历史记录） -------------------
class ToolStats:
    def __init__(self, tool_id, name):
        self.tool_id = tool_id
        self.name = name
        self.status = 0  # 0=缺失，1=存在
        self.update_count = 0  # 状态更新次数
        self.last_update_time = "未更新"  # 最后更新时间
        # 新增：近10次检测历史，deque自动维护长度，左侧为最新，右侧为最旧
        self.history = deque(maxlen=MAX_HISTORY)

    def update_status(self, new_status):
        """更新工具状态并记录历史"""
        # 无论状态是否变化，都记录本次检测结果
        self.history.appendleft(new_status)
        status_changed = False
        
        if self.status != new_status:
            self.status = new_status
            self.update_count += 1
            self.last_update_time = QDateTime.currentDateTime().toString("yyyy-MM-dd hh:mm:ss.zzz")
            status_changed = True
        
        return status_changed

    def get_history_str(self):
        """将历史记录转换为字符串（存在=✅，缺失=❌）"""
        if not self.history:
            return "无记录"
        history_str = ""
        for s in self.history:
            history_str += "✅" if s == 1 else "❌"
        # 补全空位（不足10条时显示-）
        if len(self.history) < MAX_HISTORY:
            history_str += "-" * (MAX_HISTORY - len(self.history))
        return history_str

# ------------------- LORA串口接收线程（保持原有功能） -------------------
class SerialThread(QThread):
    log_signal = pyqtSignal(str)          
    status_signal = pyqtSignal(list)      

    def __init__(self, port, baudrate=115200):
        super().__init__()
        self.port = port
        self.baudrate = baudrate
        self.serial = None
        self.is_running = True
        self.rx_buf = bytearray()  # 接收缓冲区

    def run(self):
        """线程主循环：简化解析，优先获取状态"""
        self.log_signal.emit(f"🔍 打开串口：{self.port}（115200波特率）")
        try:
            self.serial = serial.Serial(
                port=self.port,
                baudrate=self.baudrate,
                timeout=0.1,
                parity=serial.PARITY_NONE,
                stopbits=serial.STOPBITS_ONE,
                bytesize=serial.EIGHTBITS
            )
            self.log_signal.emit(f"✅ 串口打开成功！")
            
            while self.is_running and self.serial.is_open:
                # 读取所有可用数据
                if self.serial.in_waiting > 0:
                    new_data = self.serial.read(self.serial.in_waiting)
                    self.rx_buf.extend(new_data)
                    self.log_signal.emit(f"🅿️  接收数据({len(new_data)}字节)：{[hex(b) for b in new_data]}")
                    self.parse_data()  # 解析缓冲区
                self.msleep(10)
        except Exception as e:
            self.log_signal.emit(f"❌ 串口异常：{str(e)}")

    def parse_data(self):
        """简化解析：找到帧头后直接提取8个状态字节"""
        while len(self.rx_buf) >= 11:  # 至少包含帧头+命令字+8状态
            # 1. 找帧头(AA 55)
            hdr_idx = -1
            for i in range(len(self.rx_buf)-1):
                if self.rx_buf[i] == HDR1 and self.rx_buf[i+1] == HDR2:
                    hdr_idx = i
                    break
            if hdr_idx == -1:
                self.rx_buf.pop(0)  # 移除无效字节
                continue

            # 2. 提取命令字和状态（忽略校验和，先保证状态解析）
            if hdr_idx + 3 + TOOL_COUNT > len(self.rx_buf):
                break  # 数据不足，等待后续
            cmd = self.rx_buf[hdr_idx+2]
            if cmd != CMD_TOOL_LIST:
                self.rx_buf = self.rx_buf[hdr_idx+1:]  # 跳过无效命令
                continue

            # 3. 提取8个状态字节
            status_bytes = self.rx_buf[hdr_idx+3 : hdr_idx+3+TOOL_COUNT]
            self.log_signal.emit(f"📊 提取状态字节：{[hex(b) for b in status_bytes]}")
            self.parse_tool_status(status_bytes)

            # 4. 跳过当前包（直接到结束符位置）
            eot_idx = hdr_idx + 3 + TOOL_COUNT + 2  # 状态+校验和+结束符
            self.rx_buf = self.rx_buf[eot_idx:] if eot_idx < len(self.rx_buf) else bytearray()

    def parse_tool_status(self, status_bytes):
        """解析状态字节（强制1=存在，0=缺失）"""
        if len(status_bytes) != TOOL_COUNT:
            self.log_signal.emit(f"⚠️  状态长度错误：{len(status_bytes)}（期望8）")
            return
        tool_status = [1 if b == 1 else 0 for b in status_bytes]
        self.status_signal.emit(tool_status)
        exist = [TOOL_NAMES[i] for i, s in enumerate(tool_status) if s==1]
        missing = [TOOL_NAMES[i] for i, s in enumerate(tool_status) if s==0]
        self.log_signal.emit(f"✅ 状态：存在{exist} | 缺失{missing}")

    def send_speak_command(self, tool_status):
        """发送播报指令到ESP32"""
        if not self.serial or not self.serial.is_open:
            self.log_signal.emit("❌ 串口未打开，无法发送播报指令")
            return
        
        # 构造播报指令包：AA 55 60 + 8状态 + 校验和 + 0D
        pkt_body = [CMD_SPEAK] + tool_status
        checksum = 0
        for byte in pkt_body:
            checksum ^= byte
        pkt = bytearray([HDR1, HDR2]) + bytearray(pkt_body) + bytearray([checksum & 0xFF, EOT])
        
        try:
            self.serial.write(pkt)
            self.log_signal.emit(f"📤 发送播报指令：{[hex(b) for b in pkt]}")
            # 日志输出播报内容
            exist_tools = [TOOL_NAMES[i] for i, s in enumerate(tool_status) if s == 1]
            missing_tools = [TOOL_NAMES[i] for i, s in enumerate(tool_status) if s == 0]
            if not missing_tools:
                self.log_signal.emit("📢 指令内容：工具齐全，通过")
            else:
                self.log_signal.emit(f"📢 指令内容：工具缺少{missing_tools}，不通过")
        except Exception as e:
            self.log_signal.emit(f"❌ 发送播报指令失败：{e}")

    def stop(self):
        """停止线程"""
        self.is_running = False
        if self.serial and self.serial.is_open:
            self.serial.close()
            self.log_signal.emit(f"🔌 串口已关闭")
        self.wait(1000)

# ------------------- 主窗口（新增近10次检测统计） -------------------
class ToolMonitorWindow(QMainWindow):
    main_log_signal = pyqtSignal(str)  

    def __init__(self):
        super().__init__()
        self.setWindowTitle("工具箱状态监控系统（近10次检测统计）")
        self.setGeometry(100, 100, 1500, 1000)
        self.setStyleSheet(f"background-color: {StyleConfig.BACKGROUND_COLOR};")
        self.serial_thread = None
        self.tool_status = [0] * TOOL_COUNT  # 初始全部缺失
        self.last_update_time = ""  # 记录最后状态更新时间
        
        # 初始化工具统计数据
        self.tool_stats = [ToolStats(i, TOOL_NAMES[i]) for i in range(TOOL_COUNT)]
        
        self.init_ui()
        self.main_log_signal.connect(self.log_display)
        
        # 状态更新定时器（100ms刷新UI）
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_tool_ui)
        self.update_timer.start(100)
        
        # 时钟刷新定时器（1秒更新一次）
        self.clock_timer = QTimer()
        self.clock_timer.timeout.connect(self.update_clock)
        self.clock_timer.start(1000)
        self.update_clock()  # 初始化时钟显示

    def init_ui(self):
        """初始化UI界面（扩展统计表格）"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(20)
        main_layout.setContentsMargins(25, 25, 25, 25)

        # 标题栏（时钟+更新时间+连接状态）
        title_layout = QHBoxLayout()
        title_label = QLabel("工具箱状态监控系统")
        title_label.setFont(QFont(StyleConfig.FONT_MAIN, 24, QFont.Bold))
        title_label.setStyleSheet(f"color: {StyleConfig.PRIMARY_COLOR};")
        title_label.setAlignment(Qt.AlignCenter)
        
        # 实时时钟标签
        self.clock_label = QLabel("")
        self.clock_label.setStyleSheet(StyleConfig.CLOCK_LABEL_STYLE)
        
        # 最后更新时间标签
        self.update_time_label = QLabel("最后更新：无")
        self.update_time_label.setFont(QFont(StyleConfig.FONT_MAIN, StyleConfig.FONT_SIZE_NORMAL))
        self.update_time_label.setStyleSheet(f"color: {StyleConfig.TEXT_SECONDARY};")
        
        self.status_indicator = QLabel("● 未连接")
        self.status_indicator.setFont(QFont(StyleConfig.FONT_MAIN, 16, QFont.Bold))
        self.status_indicator.setStyleSheet(f"color: {StyleConfig.DANGER_COLOR};")
        
        title_layout.addStretch()
        title_layout.addWidget(title_label)
        title_layout.addWidget(self.clock_label)
        title_layout.addWidget(self.update_time_label)
        title_layout.addWidget(self.status_indicator)
        title_layout.addStretch()
        main_layout.addLayout(title_layout)

        # 1. 串口控制区（适配LORA 115200波特率）
        serial_group = QGroupBox("串口设置（LORA透传）")
        serial_group.setStyleSheet(StyleConfig.GROUP_BOX_STYLE)
        serial_layout = QHBoxLayout(serial_group)
        serial_layout.setSpacing(15)
        serial_layout.setContentsMargins(20, 20, 20, 20)
        
        port_label = QLabel("串口：")
        port_label.setFont(QFont(StyleConfig.FONT_MAIN, StyleConfig.FONT_SIZE_LARGE))
        port_label.setStyleSheet(f"color: {StyleConfig.TEXT_PRIMARY};")
        serial_layout.addWidget(port_label)
        
        self.port_combo = QComboBox()
        self.port_combo.setStyleSheet(StyleConfig.COMBOBOX_STYLE)
        self.refresh_ports()  # 刷新可用串口
        serial_layout.addWidget(self.port_combo)
        
        self.refresh_btn = QPushButton("刷新串口")
        self.refresh_btn.setStyleSheet(StyleConfig.BUTTON_DEFAULT_STYLE)
        self.refresh_btn.clicked.connect(self.refresh_ports)
        serial_layout.addWidget(self.refresh_btn)
        
        self.connect_btn = QPushButton("打开串口")
        self.connect_btn.setStyleSheet(StyleConfig.BUTTON_DEFAULT_STYLE)
        self.connect_btn.clicked.connect(self.toggle_serial)
        serial_layout.addWidget(self.connect_btn)
        
        # 波特率显示（固定115200，与LORA匹配）
        baud_label = QLabel("波特率：115200（LORA透传固定）")
        baud_label.setFont(QFont(StyleConfig.FONT_MAIN, StyleConfig.FONT_SIZE_NORMAL))
        baud_label.setStyleSheet(f"color: {StyleConfig.PRIMARY_COLOR}; font-weight: bold;")
        serial_layout.addStretch()
        serial_layout.addWidget(baud_label)
        
        main_layout.addWidget(serial_group)

        # 2. 工具状态显示区（可视化存在/缺失）
        tool_group = QGroupBox("工具状态监控")
        tool_group.setStyleSheet(StyleConfig.GROUP_BOX_STYLE)
        tool_layout = QGridLayout(tool_group)
        tool_layout.setSpacing(15)
        tool_layout.setContentsMargins(20, 20, 20, 20)
        self.tool_labels = []
        
        for i, name in enumerate(TOOL_NAMES):
            label = QLabel(name)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet(StyleConfig.LABEL_TOOL_MISSING)  # 初始缺失
            self.tool_labels.append(label)
            # 4列布局，增加间距
            tool_layout.addWidget(label, i//4, i%4)  
        main_layout.addWidget(tool_group)

        # 3. 统计表格区（新增近10次检测列）
        stats_group = QGroupBox("工具状态统计表格（近10次检测）")
        stats_group.setStyleSheet(StyleConfig.GROUP_BOX_STYLE)
        stats_layout = QVBoxLayout(stats_group)
        stats_layout.setSpacing(15)
        stats_layout.setContentsMargins(20, 20, 20, 20)
        
        # 统计筛选栏
        filter_layout = QHBoxLayout()
        
        # 显示存在/缺失筛选
        self.show_exist_check = QCheckBox("显示存在的工具")
        self.show_exist_check.setChecked(True)
        self.show_exist_check.setFont(QFont(StyleConfig.FONT_MAIN, StyleConfig.FONT_SIZE_NORMAL))
        self.show_exist_check.stateChanged.connect(self.filter_table)
        
        self.show_missing_check = QCheckBox("显示缺失的工具")
        self.show_missing_check.setChecked(True)
        self.show_missing_check.setFont(QFont(StyleConfig.FONT_MAIN, StyleConfig.FONT_SIZE_NORMAL))
        self.show_missing_check.stateChanged.connect(self.filter_table)
        
        # 统计摘要标签
        self.stats_summary_label = QLabel("统计：存在 0 / 缺失 8 / 总计 8 | 历史记录最大条数：10")
        self.stats_summary_label.setStyleSheet(StyleConfig.STATS_LABEL_STYLE)
        
        filter_layout.addWidget(self.show_exist_check)
        filter_layout.addWidget(self.show_missing_check)
        filter_layout.addStretch()
        filter_layout.addWidget(self.stats_summary_label)
        stats_layout.addLayout(filter_layout)
        
        # 统计表格
        self.stats_table = QTableWidget()
        self.stats_table.setStyleSheet(StyleConfig.TABLE_STYLE)
        # 表格列：ID、工具名称、当前状态、更新次数、最后更新时间、近10次检测
        self.stats_table.setColumnCount(6)
        self.stats_table.setHorizontalHeaderLabels(["工具ID", "工具名称", "当前状态", "更新次数", "最后更新时间", "近10次检测"])
        # 设置表格行数
        self.stats_table.setRowCount(TOOL_COUNT)
        # 表格属性配置
        self.stats_table.setEditTriggers(QAbstractItemView.NoEditTriggers)  # 禁止编辑
        self.stats_table.setSelectionBehavior(QAbstractItemView.SelectRows)  # 整行选择
        self.stats_table.setSelectionMode(QAbstractItemView.SingleSelection)  # 单选
        # 列宽自适应
        self.stats_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.stats_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.stats_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.stats_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.stats_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.Stretch)
        self.stats_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeToContents)
        
        # 初始化表格数据
        self.init_stats_table()
        stats_layout.addWidget(self.stats_table)
        
        main_layout.addWidget(stats_group)

        # 4. 操作按钮区（新增重置历史按钮）
        btn_group = QGroupBox("快捷操作")
        btn_group.setStyleSheet(StyleConfig.GROUP_BOX_STYLE)
        btn_layout = QHBoxLayout(btn_group)
        btn_layout.setSpacing(15)
        btn_layout.setContentsMargins(20, 20, 20, 20)
        
        self.clear_btn = QPushButton("清空日志")
        self.clear_btn.setStyleSheet(StyleConfig.BUTTON_DEFAULT_STYLE)
        self.clear_btn.clicked.connect(lambda: self.log_text.clear())
        btn_layout.addWidget(self.clear_btn)
        
        self.test_full_btn = QPushButton("测试：工具齐全")
        self.test_full_btn.setStyleSheet(StyleConfig.BUTTON_SUCCESS_STYLE)
        self.test_full_btn.clicked.connect(lambda: self.update_tool_status([1]*8))
        btn_layout.addWidget(self.test_full_btn)
        
        self.test_empty_btn = QPushButton("测试：全部缺失")
        self.test_empty_btn.setStyleSheet(StyleConfig.BUTTON_DANGER_STYLE)
        self.test_empty_btn.clicked.connect(lambda: self.update_tool_status([0]*8))
        btn_layout.addWidget(self.test_empty_btn)
        
        self.reset_btn = QPushButton("重置状态")
        self.reset_btn.setStyleSheet(StyleConfig.BUTTON_WARNING_STYLE)
        self.reset_btn.clicked.connect(self.reset_tool_status)
        btn_layout.addWidget(self.reset_btn)
        
        self.reset_stats_btn = QPushButton("重置统计数据")
        self.reset_stats_btn.setStyleSheet(f"""
            QPushButton {{
                font-family: {StyleConfig.FONT_MAIN};
                font-size: {StyleConfig.FONT_SIZE_NORMAL}px;
                font-weight: 500;
                background-color: #64748B;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
                margin: 4px;
            }}
            QPushButton:hover {{
                background-color: #475569;
            }}
            QPushButton:pressed {{
                background-color: #334155;
            }}
        """)
        self.reset_stats_btn.clicked.connect(self.reset_stats_data)
        btn_layout.addWidget(self.reset_stats_btn)

        # 新增：重置历史记录按钮
        self.reset_history_btn = QPushButton("重置历史记录")
        self.reset_history_btn.setStyleSheet(f"""
            QPushButton {{
                font-family: {StyleConfig.FONT_MAIN};
                font-size: {StyleConfig.FONT_SIZE_NORMAL}px;
                font-weight: 500;
                background-color: #9333EA;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
                margin: 4px;
            }}
            QPushButton:hover {{
                background-color: #7E22CE;
            }}
            QPushButton:pressed {{
                background-color: #6B21A8;
            }}
        """)
        self.reset_history_btn.clicked.connect(self.reset_history_data)
        btn_layout.addWidget(self.reset_history_btn)
        
        # 播报按钮
        self.speak_btn = QPushButton("语音播报当前状态")
        self.speak_btn.setStyleSheet(f"""
            QPushButton {{
                font-family: {StyleConfig.FONT_MAIN};
                font-size: {StyleConfig.FONT_SIZE_NORMAL}px;
                font-weight: 500;
                background-color: #8B5CF6;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 16px;
                margin: 4px;
            }}
            QPushButton:hover {{
                background-color: #7C3AED;
            }}
            QPushButton:pressed {{
                background-color: #6D28D9;
            }}
            QPushButton:disabled {{
                background-color: {StyleConfig.TEXT_SECONDARY};
                color: {StyleConfig.CARD_COLOR};
            }}
        """)
        self.speak_btn.clicked.connect(self.send_speak_command)
        self.speak_btn.setEnabled(False)  # 初始禁用
        btn_layout.addWidget(self.speak_btn)
        
        btn_layout.addStretch()
        main_layout.addWidget(btn_group)

        # 5. 调试日志区（显示LORA透传数据）
        log_group = QGroupBox("调试日志（LORA透传数据）")
        log_group.setStyleSheet(StyleConfig.GROUP_BOX_STYLE)
        log_layout = QVBoxLayout(log_group)
        log_layout.setContentsMargins(20, 20, 20, 20)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet(StyleConfig.TEXT_EDIT_STYLE)
        log_layout.addWidget(self.log_text)
        main_layout.addWidget(log_group, stretch=1)

    def init_stats_table(self):
        """初始化统计表格数据（新增近10次检测列）"""
        for i, stats in enumerate(self.tool_stats):
            # 工具ID
            id_item = QTableWidgetItem(str(stats.tool_id))
            id_item.setTextAlignment(Qt.AlignCenter)
            self.stats_table.setItem(i, 0, id_item)
            
            # 工具名称
            name_item = QTableWidgetItem(stats.name)
            self.stats_table.setItem(i, 1, name_item)
            
            # 当前状态
            self.update_table_status(i, stats.status)
            
            # 更新次数
            count_item = QTableWidgetItem(str(stats.update_count))
            count_item.setTextAlignment(Qt.AlignCenter)
            self.stats_table.setItem(i, 3, count_item)
            
            # 最后更新时间
            time_item = QTableWidgetItem(stats.last_update_time)
            self.stats_table.setItem(i, 4, time_item)
            
            # 近10次检测
            self.update_table_history(i)
        
        # 更新统计摘要
        self.update_stats_summary()

    def update_table_status(self, row, status):
        """更新表格中的状态显示"""
        status_text = "存在" if status == 1 else "缺失"
        status_item = QTableWidgetItem(status_text)
        status_item.setTextAlignment(Qt.AlignCenter)
        
        # 设置状态文字颜色
        if status == 1:
            status_item.setForeground(QColor(StyleConfig.SUCCESS_COLOR))
        else:
            status_item.setForeground(QColor(StyleConfig.DANGER_COLOR))
        
        self.stats_table.setItem(row, 2, status_item)

    def update_table_history(self, row):
        """更新表格中的近10次检测记录"""
        stats = self.tool_stats[row]
        history_str = stats.get_history_str()
        history_item = QTableWidgetItem(history_str)
        history_item.setTextAlignment(Qt.AlignCenter)
        history_item.setFont(QFont("Consolas", 14))  # 等宽字体，对齐更整齐
        self.stats_table.setItem(row, 5, history_item)

    def update_stats_summary(self):
        """更新统计摘要信息"""
        exist_count = sum(1 for stats in self.tool_stats if stats.status == 1)
        missing_count = TOOL_COUNT - exist_count
        self.stats_summary_label.setText(f"统计：存在 {exist_count} / 缺失 {missing_count} / 总计 {TOOL_COUNT} | 历史记录最大条数：{MAX_HISTORY}")

    def filter_table(self):
        """根据筛选条件显示/隐藏表格行"""
        show_exist = self.show_exist_check.isChecked()
        show_missing = self.show_missing_check.isChecked()
        
        for i, stats in enumerate(self.tool_stats):
            if stats.status == 1 and show_exist:
                self.stats_table.showRow(i)
            elif stats.status == 0 and show_missing:
                self.stats_table.showRow(i)
            else:
                self.stats_table.hideRow(i)

    def reset_stats_data(self):
        """重置所有工具的统计数据"""
        for stats in self.tool_stats:
            stats.update_count = 0
            stats.last_update_time = "未更新"
            # 更新表格
            count_item = QTableWidgetItem(str(stats.update_count))
            count_item.setTextAlignment(Qt.AlignCenter)
            self.stats_table.setItem(stats.tool_id, 3, count_item)
            
            time_item = QTableWidgetItem(stats.last_update_time)
            self.stats_table.setItem(stats.tool_id, 4, time_item)
        
        self.main_log_signal.emit("🔄 统计数据已重置")
        self.update_stats_summary()

    def reset_history_data(self):
        """重置所有工具的历史记录"""
        for stats in self.tool_stats:
            stats.history.clear()
            self.update_table_history(stats.tool_id)
        
        self.main_log_signal.emit("🔄 所有工具的近10次检测历史已清空")

    def update_clock(self):
        """更新实时时钟显示"""
        current_time = QDateTime.currentDateTime().toString("yyyy-MM-dd hh:mm:ss")
        self.clock_label.setText(current_time)

    def refresh_ports(self):
        """刷新可用串口列表"""
        self.port_combo.clear()
        try:
            ports = serial.tools.list_ports.comports()
            self.main_log_signal.emit(f"🔍 扫描到串口数量：{len(ports)}")
            for port in ports:
                port_info = f"{port.device} - {port.description}"
                self.port_combo.addItem(port_info)
                self.main_log_signal.emit(f"📌 发现串口：{port_info}")
        except Exception as e:
            self.main_log_signal.emit(f"❌ 刷新串口失败：{e}")

    def toggle_serial(self):
        """打开/关闭串口（控制LORA数据接收）"""
        if self.serial_thread and self.serial_thread.isRunning():
            # 停止串口线程
            self.serial_thread.stop()
            self.connect_btn.setText("打开串口")
            self.status_indicator.setText("● 未连接")
            self.status_indicator.setStyleSheet(f"color: {StyleConfig.DANGER_COLOR};")
            self.speak_btn.setEnabled(False)
            self.main_log_signal.emit("🔌 LORA串口已断开")
        else:
            # 启动串口线程
            port_text = self.port_combo.currentText()
            if not port_text:
                self.main_log_signal.emit("❌ 请先选择串口！")
                return
            port = port_text.split(" - ")[0]
            self.serial_thread = SerialThread(port)
            self.serial_thread.log_signal.connect(self.log_display)
            self.serial_thread.status_signal.connect(self.update_tool_status)
            self.serial_thread.start()
            self.connect_btn.setText("关闭串口")
            self.status_indicator.setText("● 已连接")
            self.status_indicator.setStyleSheet(f"color: {StyleConfig.SUCCESS_COLOR};")
            self.speak_btn.setEnabled(True)
            self.main_log_signal.emit(f"🔌 启动LORA串口线程：{port}（115200波特率）")

    def log_display(self, msg):
        """显示日志（带毫秒级时间戳，区分不同类型消息）"""
        # 毫秒级精准时间戳
        timestamp = QDateTime.currentDateTime().toString("[yyyy-MM-dd hh:mm:ss.zzz]")
        # 按消息类型设置颜色
        if "❌" in msg:
            self.log_text.setTextColor(QColor(StyleConfig.DANGER_COLOR))
        elif "✅" in msg:
            self.log_text.setTextColor(QColor(StyleConfig.SUCCESS_COLOR))
        elif "⚠️" in msg:
            self.log_text.setTextColor(QColor(StyleConfig.WARNING_COLOR))
        elif "🔍" in msg or "📌" in msg or "📤" in msg:
            self.log_text.setTextColor(QColor(StyleConfig.PRIMARY_COLOR))
        elif "📢" in msg:
            self.log_text.setTextColor(QColor("#8B5CF6"))
        else:
            self.log_text.setTextColor(QColor(StyleConfig.TEXT_PRIMARY))
            
        self.log_text.append(f"{timestamp} {msg}")
        self.log_text.setTextColor(QColor(StyleConfig.TEXT_PRIMARY))  # 恢复默认颜色
        self.log_text.moveCursor(self.log_text.textCursor().End)  # 自动滚动到底部

    def update_tool_status(self, status):
        """更新工具状态（来自LORA解析），并同步历史记录"""
        if len(status) != TOOL_COUNT:
            self.main_log_signal.emit(f"⚠️  状态长度错误：{len(status)}（期望8）")
            return
        
        self.tool_status = status
        # 记录并显示最后更新时间
        self.last_update_time = QDateTime.currentDateTime().toString("yyyy-MM-dd hh:mm:ss.zzz")
        self.update_time_label.setText(f"最后更新：{self.last_update_time}")
        
        # 更新每个工具的统计数据、状态和历史记录
        for i, new_status in enumerate(status):
            stats = self.tool_stats[i]
            status_changed = stats.update_status(new_status)
            
            # 更新表格状态（仅状态变化时）
            if status_changed:
                self.update_table_status(i, new_status)
                # 更新更新次数
                count_item = QTableWidgetItem(str(stats.update_count))
                count_item.setTextAlignment(Qt.AlignCenter)
                self.stats_table.setItem(i, 3, count_item)
                # 更新最后更新时间
                time_item = QTableWidgetItem(stats.last_update_time)
                self.stats_table.setItem(i, 4, time_item)
            
            # 每次检测都更新历史记录列
            self.update_table_history(i)
        
        # 更新统计摘要和筛选
        self.update_stats_summary()
        self.filter_table()
        
        # 日志输出状态摘要
        exist_tools = [TOOL_NAMES[i] for i, s in enumerate(status) if s == 1]
        missing_tools = [TOOL_NAMES[i] for i, s in enumerate(status) if s == 0]
        self.main_log_signal.emit(f"📋 状态更新：\n  存在：{exist_tools if exist_tools else '无'}\n  缺失：{missing_tools if missing_tools else '无'}")

    def update_tool_ui(self):
        """更新工具状态UI显示（优化样式）"""
        for i, (status, label) in enumerate(zip(self.tool_status, self.tool_labels)):
            if status == 1:
                # 存在：渐变绿色背景
                label.setStyleSheet(StyleConfig.LABEL_TOOL_EXIST)
            else:
                # 缺失：渐变红色背景
                label.setStyleSheet(StyleConfig.LABEL_TOOL_MISSING)

    def reset_tool_status(self):
        """重置所有工具状态为缺失"""
        self.tool_status = [0] * TOOL_COUNT
        # 同步统计数据和历史记录
        for i in range(TOOL_COUNT):
            stats = self.tool_stats[i]
            status_changed = stats.update_status(0)
            
            if status_changed:
                self.update_table_status(i, 0)
                count_item = QTableWidgetItem(str(stats.update_count))
                count_item.setTextAlignment(Qt.AlignCenter)
                self.stats_table.setItem(i, 3, count_item)
                time_item = QTableWidgetItem(stats.last_update_time)
                self.stats_table.setItem(i, 4, time_item)
            
            self.update_table_history(i)
        
        self.update_stats_summary()
        self.filter_table()
        self.main_log_signal.emit("🔄 工具状态已重置为全部缺失")

    def send_speak_command(self):
        """发送播报指令到ESP32"""
        if not self.serial_thread or not self.serial_thread.isRunning():
            self.main_log_signal.emit("❌ 串口未连接，无法发送播报指令")
            return
        self.serial_thread.send_speak_command(self.tool_status)

    def closeEvent(self, event):
        """窗口关闭事件（释放资源）"""
        self.update_timer.stop()
        self.clock_timer.stop()  # 停止时钟定时器
        if self.serial_thread:
            self.serial_thread.stop()
        self.main_log_signal.emit("👋 程序已退出")
        event.accept()

# ------------------- 主程序入口 -------------------
if __name__ == "__main__":
    # 检查依赖
    missing_deps = []
    try:
        import serial
    except ImportError:
        missing_deps.append("pyserial")
    try:
        from PyQt5.QtWidgets import *
        from PyQt5.QtCore import *
        from PyQt5.QtGui import *
    except ImportError:
        missing_deps.append("pyqt5")
    
    if missing_deps:
        print(f"请先安装依赖：pip install {' '.join(missing_deps)}")
        sys.exit(1)
    
    # 启动应用
    app = QApplication(sys.argv)
    app.setStyle("Fusion")  # 统一跨平台样式
    window = ToolMonitorWindow()
    window.show()
    sys.exit(app.exec_())