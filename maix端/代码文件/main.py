from maix import camera, display, image, nn, app, pinmap
import struct, os, serial, time, threading
import sys

# ------------------- 核心配置 -------------------
SERIAL_PORT = "/dev/ttyS1"  # MaixCAM Pro的UART1对应引脚A18(RX)/A19(TX)
BAUDRATE = 115200            # 与LORA01的串口波特率一致
TIMEOUT = 1
HDR1 = 0xAA
HDR2 = 0x55
CMD_TOOL_LIST = 0x50
EOT = 0x0D  # 结束符

# 工具列表（8类）
TOOL_MAP = {
    0: "钢卷尺",
    1: "内六角扳手",
    2: "电工胶带",
    3: "钢丝钳",
    4: "一字螺丝刀",
    5: "十字螺丝刀",
    6: "羊角锤",
    7: "测电笔"
}
TOOL_COUNT = 8

# 模型ID映射
MODEL_TO_TOOL_ID = {
    5: 0, 
    6: 1, 
    7: 2, 
    0: 3, 
    1: 4, 
    2: 5, 
    3: 6, 
    4: 7
}
VALID_MODEL_IDS = list(MODEL_TO_TOOL_ID.keys())

# 配置项
CONF_THRESHOLD = 0.6       # 识别置信度阈值
STATUS_STABLE_DELAY = 0.6  # 防抖延迟（秒）
send_lock = threading.Lock()

# 全局状态
uart = None
detector = None
last_valid_status = [0] * TOOL_COUNT  # 上一次有效状态
current_stable_status = [0] * TOOL_COUNT  # 当前稳定状态
status_change_flag = False  # 状态变化标记
has_sent_current = False    # 标记当前识别状态是否已发送

# ------------------- 工具函数 -------------------
def calc_checksum(data):
    """计算校验和：命令字+8个状态字节的异或和"""
    checksum = 0
    for byte in data:
        checksum ^= byte
    return checksum & 0xFF

def send_tool_status(tool_status):
    """通过LORA发送工具状态（11字节包：AA 55 50 + 8状态 + 校验和 + 0D）"""
    global uart, has_sent_current
    if not uart or has_sent_current:
        return

    with send_lock:
        # 构造11字节数据包
        pkt_body = [CMD_TOOL_LIST] + tool_status
        checksum = calc_checksum(pkt_body)
        pkt = bytearray([HDR1, HDR2]) + bytearray(pkt_body) + bytearray([checksum, EOT])

        try:
            uart.write(pkt)
            # 打印日志
            exist_tools = [TOOL_MAP[i] for i in range(TOOL_COUNT) if tool_status[i] == 1]
            missing_tools = [TOOL_MAP[i] for i in range(TOOL_COUNT) if tool_status[i] == 0]
            print(f"\n📤 发送状态包（LORA）：")
            print(f"   数据包：{[hex(b) for b in pkt]}")
            print(f"   存在：{exist_tools if exist_tools else '无'}")
            print(f"   缺失：{missing_tools if missing_tools else '无'}")
            has_sent_current = True
        except Exception as e:
            print(f"❌ LORA发送失败：{e}")

# ------------------- 硬件初始化 -------------------
def init_hardware():
    global uart
    # 配置UART1引脚（A18=RX, A19=TX）
    pinmap.set_pin_function("A18", "UART1_RX")
    pinmap.set_pin_function("A19", "UART1_TX")
    try:
        uart = serial.Serial(SERIAL_PORT, BAUDRATE, timeout=TIMEOUT)
        print(f"📡 LORA01串口初始化成功：{SERIAL_PORT}")
        return True
    except Exception as e:
        print(f"❌ LORA01串口初始化失败：{e}")
        return False

# ------------------- 主程序 -------------------
if __name__ == "__main__":
    print("=== MaixCAM Pro 工具检测系统（LORA版）===")
    if not init_hardware():
        sys.exit(1)

    # 加载模型（替换为你的工具识别模型路径）
    model_path = "model_24596.mud"
    if not os.path.exists(model_path):
        model_path = "/root/models/maixhub/245996/model_245996.mud"
    try:
        detector = nn.YOLOv5(model=model_path)
        print(f"📦 模型加载成功：{model_path}")
    except Exception as e:
        print(f"❌ 模型加载失败：{e}")
        sys.exit(1)

    # 初始化摄像头
    cam = camera.Camera(detector.input_width(), detector.input_height(), detector.input_format())
    dis = display.Display()
    print(f"🎥 摄像头初始化成功")

    print("\n🚀 开始工具识别...")
    print(f"⚠️  防抖延迟：{STATUS_STABLE_DELAY}s | 置信度：{CONF_THRESHOLD}")

    # 状态防抖变量
    status_record = []
    status_record_max_len = 5
    last_send_time = 0

    while not app.need_exit():
        img = cam.read()
        if img is None:
            time.sleep(0.01)
            continue
        
        # 1. 识别工具
        objs = detector.detect(img, conf_th=CONF_THRESHOLD)
        
        # 2. 生成当前状态
        current_status = [0] * TOOL_COUNT
        for obj in objs:
            if obj.class_id in VALID_MODEL_IDS and obj.score >= CONF_THRESHOLD:
                tool_id = MODEL_TO_TOOL_ID[obj.class_id]
                current_status[tool_id] = 1

        # 3. 防抖处理
        status_record.append(current_status)
        if len(status_record) > status_record_max_len:
            status_record.pop(0)
        is_stable = all(s == status_record[0] for s in status_record)
        if is_stable:
            current_stable_status = status_record[0].copy()

        # 4. 状态变化触发发送
        current_time = time.time()
        tool_detected = sum(current_stable_status) > 0
        
        if current_stable_status != last_valid_status:
            has_sent_current = False
            last_valid_status = current_stable_status.copy()
            last_send_time = current_time
            status_change_flag = True
        else:
            status_change_flag = False
        
        # 稳定且未发送过，触发LORA发送
        if is_stable and tool_detected and not has_sent_current and (current_time - last_send_time > STATUS_STABLE_DELAY):
            send_tool_status(current_stable_status)
            status_change_flag = True

        # 5. 画面标注
        for obj in objs:
            if obj.class_id in VALID_MODEL_IDS and obj.score >= CONF_THRESHOLD:
                tool_id = MODEL_TO_TOOL_ID[obj.class_id]
                tool_name = TOOL_MAP[tool_id]
                color = image.COLOR_GREEN if is_stable else image.COLOR_RED
                img.draw_rect(obj.x, obj.y, obj.w, obj.h, color=color, thickness=3)
                img.draw_string(obj.x, obj.y - 20, f"{tool_name}: {obj.score:.2f}", color=color, scale=0.8)

        dis.show(img)
        time.sleep(0.05)

    # 资源释放
    if uart:
        uart.close()
    cam.close()
    dis.close()
    print("\n👋 程序已退出")