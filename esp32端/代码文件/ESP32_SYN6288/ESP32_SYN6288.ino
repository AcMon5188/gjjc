#include "UTF8ToGB2312.h"
#include <HardwareSerial.h>
#include <string.h>

// 串口分配修改：HC14 → LORA01（正点原子SX1278）
HardwareSerial LORA01(2);   // UART2 <--> LORA01模块，RX=16, TX=17
HardwareSerial SYN6288(1);  // UART1 <--> 语音模块，TX=15
HardwareSerial PC_SERIAL(0); // UART0 <--> 上位机，RX=3, TX=1

/*---------- LORA01 模块参数（与Maix端匹配） ----------*/
#define LORA_BAUDRATE 115200  // 串口波特率
#define LORA_MODE_PIN_M0 2    // 可选：M0引脚（透传模式接GND可注释）
#define LORA_MODE_PIN_M1 4    // 可选：M1引脚（透传模式接GND可注释）

/*---------- 协议常量 ----------*/
const uint8_t HDR1 = 0xAA;
const uint8_t HDR2 = 0x55;
const uint8_t CMD_TOOL_LIST = 0x50;  // Maix发送的状态包
const uint8_t CMD_SPEAK = 0x60;      // 上位机发送的播报指令
const uint8_t EOT  = 0x0D;

/*---------- 工具映射 ----------*/
typedef struct {
  uint8_t id;
  String name;
} ToolInfo;

const ToolInfo TOOL_MAP[8] = {
  {0, "钢卷尺"},
  {1, "内六角扳手"},
  {2, "电工胶带"},
  {3, "钢丝钳"},
  {4, "一字螺丝刀"},
  {5, "十字螺丝刀"},
  {6, "羊角锤"},
  {7, "测电笔"}
};
const int TOOL_COUNT = 8;

/*---------- 全局变量 ----------*/
uint8_t  rxBuf[64];
uint8_t  rxIdx = 0;
uint32_t lastRxMs = 0;
uint8_t  toolStatus[8] = {0};  // 1=存在，0=缺失
bool     needSpeak = false;    // 是否需要播报标记

/*---------- 校验和验证 ----------*/
bool verifyChecksum(uint8_t* buf, uint8_t len) {
  if (len < 11) return false; // 11字节包：帧头2+命令1+状态8+校验和1+结束符1
  uint8_t checksum = 0;
  for (int i = 2; i < len - 2; i++) { // 命令字+8状态字节
    checksum ^= buf[i];
  }
  return (checksum == buf[len - 2]) && (buf[len - 1] == EOT);
}

/*---------- 语音播报 ----------*/
void cnSay(const String& utf8Txt) {
  String gb2312Txt = GB.get(utf8Txt);
  int len = gb2312Txt.length();
  if (len == 0) return;
  
  uint8_t pkt[len + 6];
  memset(pkt, 0, sizeof(pkt));
  pkt[0] = 0xFD;
  pkt[1] = 0x00;
  pkt[2] = len + 3;
  pkt[3] = 0x01;
  pkt[4] = 0x00;
  for (int i = 0; i < len; i++) {
    pkt[5 + i] = (uint8_t)gb2312Txt[i];
  }
  pkt[len + 5] = pkt[0];
  for (int i = 1; i < len + 5; i++) {
    pkt[len + 5] ^= pkt[i];
  }
  SYN6288.write(pkt, len + 6);
  delay(300);
}

/*---------- 执行语音播报 ----------*/
void doSpeak() {
  if (!needSpeak) return;
  
  String missing = "";
  int count = 0;
  
  for (int i = 0; i < TOOL_COUNT; i++) {
    if (toolStatus[i] == 0) {  // 0=缺失
      if (count > 0) missing += "、";
      missing += TOOL_MAP[i].name;
      count++;
    }
  }

  if (count == 0) {
    cnSay("工具齐全，通过");
    Serial.println("✅ 播报：工具齐全，通过");
  } else {
    String msg = "工具缺少" + missing + "，不通过";
    cnSay(msg);
    Serial.printf("❌ 播报：工具缺少%s，不通过\n", missing.c_str());
  }
  
  needSpeak = false; // 重置播报标记
}

/*---------- 解析工具状态/播报指令 ----------*/
void parseData(uint8_t* buf, uint8_t len) {
  if (!verifyChecksum(buf, len)) {
    Serial.println("❌ 数据包校验和错误");
    return;
  }

  uint8_t cmd = buf[2];
  if (cmd == CMD_TOOL_LIST) {
    // 接收Maix的状态包，更新工具状态
    bool statusChanged = false;
    for (int i = 0; i < TOOL_COUNT; i++) {
      uint8_t newStatus = buf[3 + i];
      if (newStatus != toolStatus[i]) {
        toolStatus[i] = newStatus;
        statusChanged = true;
      }
    }
    
    if (statusChanged) {
      // 转发状态到上位机
      uint8_t pkt[11] = {HDR1, HDR2, CMD_TOOL_LIST};
      memcpy(pkt+3, toolStatus, 8);
      uint8_t checksum = pkt[2];
      for(int i=3; i<11; i++) checksum ^= pkt[i];
      pkt[9] = checksum;
      pkt[10] = EOT;
      PC_SERIAL.write(pkt, 11);
      
      Serial.println("📤 已转发Maix状态到上位机");
    }
  } 
  else if (cmd == CMD_SPEAK) {
    // 接收上位机的播报指令，更新状态并标记需要播报
    memcpy(toolStatus, buf+3, 8);
    needSpeak = true;
    Serial.println("📢 收到上位机播报指令，准备播报");
  }
}

/*---------- 初始化 ----------*/
void setup() {
  Serial.begin(115200);
  
  // 初始化LORA01模块（透传模式）
  pinMode(LORA_MODE_PIN_M0, OUTPUT);
  pinMode(LORA_MODE_PIN_M1, OUTPUT);
  digitalWrite(LORA_MODE_PIN_M0, LOW);  // M0=0, M1=0 → 透传模式
  digitalWrite(LORA_MODE_PIN_M1, LOW);
  delay(100); // 等待模式稳定
  LORA01.begin(LORA_BAUDRATE, SERIAL_8N1, 16, 17); // LORA01串口：RX=16, TX=17
  LORA01.setRxBufferSize(128);
  
  // 初始化语音模块
  SYN6288.begin(9600, SERIAL_8N1, -1, 15); // 语音模块：TX=15
  // 初始化上位机串口
  PC_SERIAL.begin(115200, SERIAL_8N1, 3, 1); // 上位机：RX=3, TX=1
  
  memset(toolStatus, 0, sizeof(toolStatus));
  cnSay("工具检测系统已启动");
  Serial.println("=== 工具缺失检测系统（LORA透传版）===");
  Serial.printf("LORA01配置：波特率=%d，模式=透传（M0=M1=LOW）\n", LORA_BAUDRATE);
}

/*---------- 主循环 ----------*/
void loop() {
  // 接收LORA01数据（Maix/上位机发送的数据包）
  while (LORA01.available()) {
    uint8_t c = LORA01.read();
    lastRxMs = millis();
    
    // 帧头检测
    if (rxIdx == 0 && c != HDR1) continue;
    if (rxIdx == 1 && c != HDR2) {
      rxIdx = (c == HDR1) ? 1 : 0;
      continue;
    }
    
    if (rxIdx < sizeof(rxBuf)) {
      rxBuf[rxIdx++] = c;
    }
    
    // 检测11字节完整数据包
    if (c == EOT && rxIdx >= 11) {
      parseData(rxBuf, rxIdx);
      rxIdx = 0;
    }
  }

  // 超时清帧
  if (millis() - lastRxMs > 300 && rxIdx > 0) {
    rxIdx = 0;
    Serial.println("⏰ LORA接收超时，清空缓冲区");
  }

  // 执行播报
  if (needSpeak) {
    doSpeak();
  }

  delay(5);
}