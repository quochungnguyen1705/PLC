# Tôi đã thiết kế lại hoàn toàn logic.py theo đúng ý bạn: bỏ toàn bộ 5 tab chật
# chội bên phải, nhường 100% không gian chính cho trình soạn thảo Ladder rộng rãi,
# và chuyển các trang chức năng lên Thanh công cụ (Toolbar) & Menu:

#   - 🎨 HMI TFT \rightarrow Mở cửa sổ nổi thiết kế & mô phỏng màn hình TFT (tự co
#     giãn đúng tỷ lệ, có bảng Lớp, kéo giãn W, H).
#   - ▶ Mô phỏng \rightarrow Mở cửa sổ nổi điều khiển nút nhấn X*, thanh trượt
#     AI*, đèn LED Y*, lọc & ép biến Force.
#   - </> C++ \rightarrow Mở cửa sổ xem toàn bộ code C++ sinh ra & cảnh báo lỗi
#     tĩnh (hoặc click thẳng vào thông báo ✔/⚠ ở thanh dưới cùng).
#   - ⚙ I/O & Nạp \rightarrow Mở cửa sổ chọn dòng MCU, cấu hình chân I/O + nhãn
#     chú thích, EEPROM, Online 115200 và trỏ avrdude.exe.
#   - 📋 Log (hoặc tự mở khi bấm ⚙ Dịch / ⬆ Nạp) \rightarrow Hiển thị tiến trình
#     biên dịch & nạp code.

# (Các cửa sổ đều dùng cơ chế Singleton: nếu đã mở sẵn mà bấm lại trên thanh công
# cụ thì tự nổi lên trước, đóng đi không bị mất dữ liệu dự án).

# Toàn bộ mã nguồn mới (logic.py - 1 file duy nhất)

import copy, json, math, os, re, shutil, struct, subprocess, tempfile, time, sys, zipfile
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Tuple, Set, Optional
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog, scrolledtext, colorchooser
try:
    import serial
    HAS_SERIAL = True
except ImportError:
    HAS_SERIAL = False
SETTINGS_FILE = "plc_studio_settings.json"
THEME = {
    "topbar_bg": "#111b27", "topbar_alt": "#1b2836", "sidebar_bg": "#e9eef3", "panel_bg": "#f7f9fb",
    "accent": "#087e8b", "accent_dark": "#066671", "emerald": "#2c9b72", "emerald_dark": "#247a5c",
    "danger": "#b94b45", "text_main": "#192633", "text_muted": "#657586", "border": "#cbd5df",
    "code_bg": "#111a23", "code_fg": "#dbe5ed",
}

MCU_PROFILES = {
    "Arduino Uno R3 (ATmega328P)": {"fqbn": "arduino:avr:uno", "adc_max": 1023, "avrdude_mcu": "atmega328p", "avrdude_prog": "arduino", "baud": "115200", "hint": "Uno R3: Digital 0..13 | Analog A0..A5 (2KB RAM)"},
    "Arduino Nano (ATmega328P)": {"fqbn": "arduino:avr:nano", "adc_max": 1023, "avrdude_mcu": "atmega328p", "avrdude_prog": "arduino", "baud": "115200", "hint": "Nano: Digital 2..13 | Analog A0..A7 (A6, A7 chi Analog)"},
    "Arduino Nano (Old Bootloader)": {"fqbn": "arduino:avr:nano:cpu=atmega328old", "adc_max": 1023, "avrdude_mcu": "atmega328p", "avrdude_prog": "arduino", "baud": "57600", "hint": "Nano CH340 doi cu (57600 baud) | Digital 2..13 | Analog A0..A7"},
    "ATmega2560 (Arduino Mega)": {"fqbn": "arduino:avr:mega", "adc_max": 1023, "avrdude_mcu": "atmega2560", "avrdude_prog": "wiring", "baud": "115200", "hint": "Mega 2560: Digital 0..53 | Analog A0..A15 | Hop cho TFT"},
    "ATmega328P (Standalone / MiniCore)": {"fqbn": "MiniCore:avr:328", "adc_max": 1023, "avrdude_mcu": "atmega328p", "avrdude_prog": "arduino", "baud": "115200", "hint": "ATmega328P roi: Digital 0..19 | Analog A0..A5"},
    "ESP32 Dev Module": {"fqbn": "esp32:esp32:esp32", "adc_max": 4095, "avrdude_mcu": "", "avrdude_prog": "", "baud": "921600", "hint": "ESP32: GPIO 0..33 (34..39 chi Input/Analog) | ADC 0..4095"},
    "Tùy chỉnh (Custom FQBN)": {"fqbn": "", "adc_max": 1023, "avrdude_mcu": "atmega328p", "avrdude_prog": "arduino", "baud": "115200", "hint": "Tu nhap FQBN va cau hinh bat ky chan GPIO nao."},
}

TFT_PROFILES = {
    "ILI9341 2.4 inch (320x240)": {"w": 320, "h": 240, "header": "Adafruit_ILI9341.h", "cls": "Adafruit_ILI9341", "family":"ILI9341"},
    "ILI9341 2.8 inch (320x240)": {"w": 320, "h": 240, "header": "Adafruit_ILI9341.h", "cls": "Adafruit_ILI9341", "family":"ILI9341"},
    "ST7789 1.3 inch (240x240)": {"w": 240, "h": 240, "header": "Adafruit_ST7789.h", "cls": "Adafruit_ST7789", "family":"ST7789"},
    "ST7789 1.54 inch (240x240)": {"w": 240, "h": 240, "header": "Adafruit_ST7789.h", "cls": "Adafruit_ST7789", "family":"ST7789"},
    "ST7789 1.9 inch (320x170)": {"w": 320, "h": 170, "header": "Adafruit_ST7789.h", "cls": "Adafruit_ST7789", "family":"ST7789"},
    "ST7789 2.0 inch (320x240)": {"w": 320, "h": 240, "header": "Adafruit_ST7789.h", "cls": "Adafruit_ST7789", "family":"ST7789"},
    "ST7735 1.8 inch (160x128)": {"w": 160, "h": 128, "header": "Adafruit_ST7735.h", "cls": "Adafruit_ST7735", "family":"ST7735"},
    # Ten cu de tuong thich voi cac du an da luu tu phien ban truoc
    "ILI9341 (320x240)": {"w": 320, "h": 240, "header": "Adafruit_ILI9341.h", "cls": "Adafruit_ILI9341", "family":"ILI9341"},
    "ST7789 (240x240)": {"w": 240, "h": 240, "header": "Adafruit_ST7789.h", "cls": "Adafruit_ST7789", "family":"ST7789"},
    "ST7735 (160x128)": {"w": 160, "h": 128, "header": "Adafruit_ST7735.h", "cls": "Adafruit_ST7735", "family":"ST7735"},
}

HMI_ICONS = ("NONE", "POWER", "PLAY", "STOP", "PAUSE", "SETTINGS", "MOTOR", "PUMP", "TEMP", "WARN", "BOLT", "UP", "DOWN", "LEFT", "RIGHT", "HOME", "CHECK")
HMI_WIDGET_TYPES = ("LABEL", "LAMP", "NUM_DISP", "NUM_EDIT", "BTN", "BAR", "GAUGE", "CHART", "SWITCH_TEXT", "ICON", "RECT")

TROUBLESHOOTING_ITEMS = (
    ("Không tìm thấy arduino-cli", "Build Log báo không tìm thấy arduino-cli.", "Arduino CLI chưa cài hoặc chưa nằm trong PATH.", "Cài Arduino CLI, thêm thư mục chương trình vào PATH rồi mở lại PLC Studio. Kiểm tra bằng: arduino-cli version."),
    ("Thiếu board core / sai FQBN", "Build báo thiếu platform/core hoặc FQBN không hợp lệ.", "Board core chưa cài hoặc MCU/FQBN đang chọn không đúng.", "Cài core phù hợp, ví dụ arduino-cli core install arduino:avr hoặc esp32:esp32; kiểm tra lại MCU trong Cấu hình I/O."),
    ("Thiếu thư viện HMI", "Lỗi nhắc Adafruit_GFX.h, Adafruit_ILI9341.h, ST7789 hoặc ST7735.", "Thiếu thư viện TFT hoặc Adafruit BusIO.", "Cài Adafruit GFX, Adafruit BusIO và driver đúng màn hình. Dùng Quản lý thư viện Arduino để thêm từ thư mục hoặc ZIP."),
    ("Không thấy cổng COM", "Quét board không tìm thấy cổng.", "Cáp USB chỉ sạc, thiếu driver CH340/CP210x hoặc board chưa kết nối.", "Dùng cáp dữ liệu, thử cổng USB khác, cài đúng driver USB-serial rồi quét lại."),
    ("COM bận / lỗi CH340", "Upload báo access denied, ser_open hoặc can't set com-state.", "Ứng dụng khác đang giữ cổng hoặc driver USB bị kẹt.", "Đóng Serial Monitor, Arduino IDE và Online Monitor; rút/cắm lại board rồi thử lại. Nếu cần chọn avrdude.exe trong Cấu hình I/O."),
    ("Arduino Nano nạp thất bại", "Compile thành công nhưng upload lỗi trên Nano.", "Nano có thể dùng bootloader cũ hoặc chọn sai board/COM.", "Thử chọn Arduino Nano (Old Bootloader), kiểm tra COM và nạp lại."),
    ("Vượt giới hạn bộ nhớ", "Build báo sketch hoặc global variables vượt giới hạn.", "Sketch vượt Flash hoặc RAM của MCU, thường do HMI nhiều trang/widget.", "Giảm widget, font và biến; hoặc dùng board có bộ nhớ lớn hơn như Mega/ESP32."),
    ("Biến I/O chưa gán chân", "Cảnh báo nói X/Y/AI chưa được gán chân.", "Biến trong Ladder/HMI chưa ánh xạ chân vật lý.", "Mở Cấu hình I/O, thêm biến đúng loại INPUT/OUTPUT/ANALOG_IN và gán chân hợp lệ."),
    ("Trùng chân TFT và I/O", "Cảnh báo báo chân được dùng đồng thời cho TFT và PLC.", "Chân CS/DC/RST/nút HMI trùng với chân I/O.", "Đổi chân trong cấu hình HMI hoặc I/O để mỗi tín hiệu dùng chân riêng."),
    ("Lỗi cú pháp C++", "Build Log có expected, not declared hoặc lỗi dòng trong sketch.", "Tên biến, toán hạng hoặc cấu hình không hợp lệ.", "Mở C++ & Cảnh báo, kiểm tra rung và biến, sau đó đối chiếu số dòng trong Build Log."),
    ("Thiếu pyserial", "Online Monitor báo thiếu pyserial hoặc không mở được serial.", "pyserial chưa cài trong môi trường PLC Studio.", "Chạy python -m pip install pyserial và đóng ứng dụng đang dùng COM."),
    ("TFT trắng hoặc sai chiều", "Màn hình trắng/đen, xoay hoặc màu không đúng.", "Sai driver, nguồn, chân SPI hoặc cấu hình khởi tạo.", "Kiểm tra model TFT, driver, dây CS/DC/RST và nguồn; thử driver/rotation đúng module."),
)


# =========================================================
# 0. LOGO & MO HINH DU LIEU
# =========================================================
def render_logo_rgba(size: int = 32):
    img = [[(0,0,0,0) for _ in range(size)] for _ in range(size)]
    rad = size * 0.22
    for y in range(size):
        for x in range(size):
            d = math.hypot(max(0.0, abs(x-(size-1)/2.0)-(size/2.0-rad-1)), max(0.0, abs(y-(size-1)/2.0)-(size/2.0-rad-1)))
            if d <= rad + 0.5: img[y][x] = (56,189,248,255) if d >= rad-1.3 else (15,23,42,255)
    lx1, lx2, ym = int(size*0.20), int(size*0.78), size//2
    for y in range(int(size*0.22), int(size*0.78)):
        for dx in range(max(1, size//14)): img[y][lx1+dx], img[y][lx2+dx] = (16,185,129,255), (56,189,248,255)
    for x in range(lx1, lx2+2): img[ym][x] = (148,163,184,255)
    pts = [(px*size, py*size) for px, py in [(0.54,0.18),(0.36,0.52),(0.50,0.52),(0.44,0.82),(0.64,0.46),(0.50,0.46)]]
    for y in range(size):
        for x in range(size):
            ins, j = False, len(pts)-1
            for i in range(len(pts)):
                xi, yi = pts[i]; xj, yj = pts[j]
                if ((yi>y)!=(yj>y)) and (x < (xj-xi)*(y-yi)/((yj-yi) or 1e-6)+xi): ins = not ins
                j = i
            if ins: img[y][x] = (250,204,21,255)
    return img



def bundle_asset_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)

def export_logo_ico(filepath: str = "plc_logo.ico", size: int = 32):
    rgba, px = render_logo_rgba(size), bytearray()
    for y in range(size-1, -1, -1):
        for x in range(size): r,g,b,a = rgba[y][x]; px.extend((b,g,r,a))
    am = b"\x00" * ((size//8)*size)
    bmp = struct.pack("<IiiHHIIiiII", 40, size, size*2, 1, 32, 0, len(px)+len(am), 0, 0, 0, 0) + bytes(px) + am
    with open(filepath, "wb") as f:
        f.write(struct.pack("<HHH", 0, 1, 1) + struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(bmp), 22) + bmp)

@dataclass
class Cell:
    elem_type: str = "EMPTY"; var: str = ""; param: int = 1000; op: str = ""; src1: str = ""; src2: str = ""; pulse_edge: bool = False

@dataclass
class Rung:
    rows: int = 4; cols: int = 8; comment: str = ""
    cells: List[List[Cell]] = field(default_factory=list); v_wires: List[List[bool]] = field(default_factory=list)
    def __post_init__(self):
        if not self.cells: self.cells = [[Cell() for _ in range(self.cols)] for _ in range(self.rows)]
        if not self.v_wires: self.v_wires = [[False for _ in range(self.cols+1)] for _ in range(self.rows-1)]

@dataclass
class HmiWidget:
    wtype: str = "LABEL"; x: int = 10; y: int = 10; w: int = 130; h: int = 24
    text: str = "Nhan"; text_off: str = "DUNG"; var: str = ""; action: str = "TOGGLE"
    target_page: int = 0; step: int = 50; min_val: int = 0; max_val: int = 1023; unit: str = ""
    fg_color: str = "#ffffff"; bg_color: str = "#1e293b"; font_size: int = 1
    bold: bool = False; italic: bool = False; align: str = "LEFT"; icon: str = "NONE"

@dataclass
class HmiPage:
    name: str = "Trang 1"; bg_color: str = "#0f172a"; widgets: List[HmiWidget] = field(default_factory=list)

@dataclass
class HmiConfig:
    enabled: bool = False; driver: str = "ILI9341 (320x240)"
    pin_cs: str = "10"; pin_dc: str = "9"; pin_rst: str = "8"
    btn_up: str = "6"; btn_down: str = "7"; btn_ok: str = "A1"; btn_back: str = "A2"
    pages: List[HmiPage] = field(default_factory=list)
    @staticmethod
    def create_default():
        p1 = HmiPage("Trang chinh", "#0f172a", [
            HmiWidget("RECT",0,0,w=320,h=28,text="",fg_color="#334155",bg_color="#1e293b"),
            HmiWidget("LABEL",8,6,text="HE THONG DIEU KHIEN",fg_color="#38bdf8",bg_color="#1e293b",bold=True,icon="BOLT"),
            HmiWidget("SWITCH_TEXT",8,36,w=130,h=22,text="DANG CHAY",text_off="DANG DUNG",var="M0",fg_color="#22c55e",bg_color="#ef4444",bold=True,align="CENTER"),
            HmiWidget("LAMP",155,38,text="Xong Y1",var="Y1",fg_color="#22c55e",bg_color="#64748b"),
            HmiWidget("NUM_DISP",8,68,w=145,h=22,text="Tan so",var="D0",unit="Hz",fg_color="#facc15",bg_color="#1e293b",bold=True),
            HmiWidget("BAR",8,98,w=175,h=22,text="AI0",var="AI0",min_val=0,max_val=1023,fg_color="#10b981",bg_color="#1e293b"),
            HmiWidget("GAUGE",200,66,w=96,h=68,text="AI0",var="AI0",min_val=0,max_val=1023,fg_color="#38bdf8",bg_color="#1e293b"),
            HmiWidget("BTN",8,165,w=135,h=30,text="CHAY/DUNG",var="M0",action="TOGGLE",fg_color="#ffffff",bg_color="#2563eb",bold=True,align="CENTER",icon="PLAY"),
            HmiWidget("BTN",160,165,w=135,h=30,text="CAI DAT",action="GOTO_PAGE",target_page=1,fg_color="#ffffff",bg_color="#475569",bold=True,align="CENTER",icon="SETTINGS"),
        ])
        p2 = HmiPage("Cai dat", "#0f172a", [
            HmiWidget("RECT",0,0,w=320,h=28,text="",fg_color="#334155",bg_color="#1e293b"),
            HmiWidget("LABEL",8,6,text="CAI DAT & BIEU DO",fg_color="#facc15",bg_color="#1e293b",bold=True,icon="SETTINGS"),
            HmiWidget("NUM_EDIT",10,38,w=230,h=26,text="Tan so D0",var="D0",step=100,min_val=0,max_val=10000,unit="Hz",fg_color="#38bdf8",bg_color="#1e293b",bold=True),
            HmiWidget("CHART",10,74,w=290,h=80,text="Song AI0",var="AI0",min_val=0,max_val=1023,fg_color="#22c55e",bg_color="#020617"),
            HmiWidget("BTN",10,165,w=140,h=30,text="QUAY LAI",action="GOTO_PAGE",target_page=0,fg_color="#ffffff",bg_color="#475569",bold=True,align="CENTER",icon="LEFT"),
        ])
        return HmiConfig(enabled=False, pages=[p1, p2])

@dataclass
class PinConfig:
    mcu_name: str = "Arduino Uno R3 (ATmega328P)"
    inputs: Dict[str, str] = field(default_factory=lambda: {"X0":"2","X1":"3","X2":"4"})
    analogs: Dict[str, str] = field(default_factory=lambda: {"AI0":"A0"})
    outputs: Dict[str, str] = field(default_factory=lambda: {"Y0":"5","Y1":"12"})
    tag_comments: Dict[str, str] = field(default_factory=lambda: {"X0":"Nap F","X1":"Start","X2":"Stop","Y0":"Xung","Y1":"Bao"})
    input_active_low: bool = True; fqbn: str = "arduino:avr:uno"; port: str = "COM3"
    scan_ms: int = 10; adc_max: int = 1023; retentive_enabled: bool = False; retentive_regs: str = "D0, D1"
    online_mon_enabled: bool = False; avrdude_path: str = ""; upload_baud: str = "Auto"

@dataclass
class PLCProject:
    rungs: List[Rung] = field(default_factory=list); config: PinConfig = field(default_factory=PinConfig); hmi: HmiConfig = field(default_factory=HmiConfig.create_default)
    @staticmethod
    def create_blank(kc=None, kh=None):
        return PLCProject([Rung(4,8)], copy.deepcopy(kc) if kc else PinConfig(), copy.deepcopy(kh) if kh else HmiConfig(pages=[HmiPage("Trang 1","#0f172a",[])]))
    @staticmethod
    def create_default():
        r1 = Rung(3,8,"Chuyen AI0 (0..1023) -> D0 (500..3000Hz) khi bat X0")
        r1.cells[0][0], r1.cells[0][1] = Cell("NO","X0"), Cell("SCALE",var="D0",src1="AI0",src2="0,1023,500,3000")
        for c in range(2,8): r1.cells[0][c] = Cell("WIRE")
        r2 = Rung(3,8,"Mach tu giu Start (X1) / Stop (X2) -> M0")
        r2.cells[0][0], r2.cells[1][0], r2.cells[0][1] = Cell("NO","X1"), Cell("NO","M0"), Cell("NC","X2")
        for c in range(2,7): r2.cells[0][c] = Cell("WIRE")
        r2.cells[0][7] = Cell("COIL","M0"); r2.v_wires[0][0] = r2.v_wires[0][1] = True
        r3 = Rung(3,8,"Phat xung PLSR tang/giam toc khi M0 ON")
        r3.cells[0][0], r3.cells[0][1] = Cell("NO","M0"), Cell("PLSR",var="Y0",param=300,src1="D0",src2="2000")
        for c in range(2,7): r3.cells[0][c] = Cell("WIRE")
        r3.cells[0][7] = Cell("COIL","Y1")
        return PLCProject([r1, r2, r3], PinConfig(), HmiConfig.create_default())
    def to_json(self): return json.dumps(asdict(self), indent=2, ensure_ascii=False)
    @staticmethod
    def from_json(raw: str):
        d = json.loads(raw); rc = d.get("config", {})
        cfg = PinConfig(str(rc.get("mcu_name","Arduino Uno R3 (ATmega328P)")), {str(k):str(v) for k,v in rc.get("inputs",{}).items()},
                        {str(k):str(v) for k,v in rc.get("analogs",{}).items()}, {str(k):str(v) for k,v in rc.get("outputs",{}).items()},
                        {str(k):str(v) for k,v in rc.get("tag_comments",{}).items()}, bool(rc.get("input_active_low",True)),
                        str(rc.get("fqbn","arduino:avr:uno")), str(rc.get("port","COM3")), int(rc.get("scan_ms",10)), int(rc.get("adc_max",1023)),
                        bool(rc.get("retentive_enabled",False)), str(rc.get("retentive_regs","D0, D1")), bool(rc.get("online_mon_enabled",False)),
                        str(rc.get("avrdude_path","")), str(rc.get("upload_baud","Auto")))
        ck = set(Cell.__dataclass_fields__.keys())
        rungs = [Rung(r["rows"], r["cols"], str(r.get("comment","")), [[Cell(**{k:v for k,v in c.items() if k in ck}) for c in row] for row in r.get("cells",[])], r.get("v_wires",[])) for r in d.get("rungs",[])] or [Rung(4,8)]
        rh = d.get("hmi")
        if rh:
            wk = set(HmiWidget.__dataclass_fields__.keys())
            pages = [HmiPage(p.get("name","Trang"), p.get("bg_color","#0f172a"), [HmiWidget(**{k:v for k,v in w.items() if k in wk}) for w in p.get("widgets",[])]) for p in rh.get("pages",[])] or [HmiPage("Trang 1","#0f172a",[])]
            hmi = HmiConfig(bool(rh.get("enabled",False)), str(rh.get("driver","ILI9341 (320x240)")), str(rh.get("pin_cs","10")), str(rh.get("pin_dc","9")), str(rh.get("pin_rst","8")),
                            str(rh.get("btn_up","6")), str(rh.get("btn_down","7")), str(rh.get("btn_ok","A1")), str(rh.get("btn_back","A2")), pages)
        else: hmi = HmiConfig.create_default()
        return PLCProject(rungs, cfg, hmi)


# =========================================================
# 1. TIEN ICH, KIEM TRA & SINH CODE C++
# =========================================================
def _hex_to_rgb565(hc):
    s = (hc or "").strip().lstrip("#")
    if len(s) != 6: return "0xFFFF"
    try: r,g,b = int(s[0:2],16), int(s[2:4],16), int(s[4:6],16); return f"0x{((r&0xF8)<<8)|((g&0xFC)<<3)|(b>>3):04X}"
    except ValueError: return "0xFFFF"

def _natural_sort_key(s): return [(0,int(p)) if p.isdigit() else (1,p.upper()) for p in re.split(r"(\d+)", s)]
def _c_str(s):
    out=[]
    for ch in str(s):
        if ch=="\\": out.append("\\\\")
        elif ch=='"': out.append('\\"')
        elif ch=="\n": out.append("\\n")
        elif ch=="\r": out.append("\\r")
        elif ch=="\t": out.append("\\t")
        elif ord(ch)<32 or ord(ch)==127: out.append(f"\\{ord(ch):03o}")
        else: out.append(ch)
    return "".join(out)

def _cpp_comment(s):
    return " ".join("".join(ch if ord(ch)>=32 and ord(ch)!=127 else " " for ch in str(s)).split())

def _arduino_library_dir():
    app_dir=os.path.dirname(os.path.abspath(sys.executable if getattr(sys,"frozen",False) else __file__))
    portable=os.path.join(app_dir,"libraries")
    try:
        os.makedirs(portable,exist_ok=True)
        fd,probe=tempfile.mkstemp(prefix=".plc_write_",dir=portable); os.close(fd); os.remove(probe)
        return portable
    except OSError:
        root=os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"),"AppData","Local")
        user_dir=os.path.join(root,"PLC Studio","libraries"); os.makedirs(user_dir,exist_ok=True)
        if os.path.isdir(portable):
            for name in os.listdir(portable):
                src,dst=os.path.join(portable,name),os.path.join(user_dir,name)
                if os.path.isdir(src) and not os.path.exists(dst): shutil.copytree(src,dst)
        return user_dir

def _arduino_library_name(folder):
    prop=os.path.join(folder,"library.properties")
    if not os.path.isfile(prop): raise ValueError("Thư mục không có library.properties ở cấp gốc.")
    with open(prop,"r",encoding="utf-8-sig") as f:
        for line in f:
            key,sep,value=line.partition("=")
            if sep and key.strip()=="name":
                name=value.strip()
                if name and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._ -]*",name): return name
                raise ValueError("Tên thư viện trong library.properties không hợp lệ.")
    raise ValueError("Không tìm thấy trường name trong library.properties.")
def _strip_ansi(t): return re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", t)

def _parse_scale(src2):
    try:
        p = [int(x.strip()) for x in src2.split(",")]
        if len(p)==4: return p[0],p[1],p[2],p[3]
    except Exception: pass
    return 0, 1023, 0, 5000

def _parse_operand(tok, counters=None):
    t = tok.strip()
    if not t: return "0", None
    mk = re.fullmatch(r"[Kk](-?\d+)", t)
    if mk: return mk.group(1), None
    if re.fullmatch(r"-?\d+", t): return t, None
    if counters and t in counters: return f"{t}.cv", None
    return t, t

def collect_all_io(project: PLCProject):
    ins, ais, outs = set(project.config.inputs), set(project.config.analogs), set(project.config.outputs)
    for rung in project.rungs:
        for row in rung.cells:
            for cell in row:
                et, v = cell.elem_type, cell.var.strip()
                if not v: continue
                vu = v.upper()
                if et in ("NO","NC"):
                    if vu.startswith("X"): ins.add(v)
                    elif vu.startswith("Y"): outs.add(v)
                elif et in ("COIL","SET","RESET","ALT","PWM","PLSY","PLSR"):
                    if vu.startswith("Y") or et in ("PWM","PLSY","PLSR"): outs.add(v)
                    if et=="PLSR" and cell.op.strip(): outs.add(cell.op.strip())
                if et in ("CMP","MATH","SCALE","PWM","PLSY","PLSR"):
                    for tok in (v, cell.src1, cell.src2):
                        _, reg = _parse_operand(tok)
                        if reg and reg.upper().startswith("AI"): ais.add(reg)
    return sorted(ins, key=_natural_sort_key), sorted(ais, key=_natural_sort_key), sorted(outs, key=_natural_sort_key)

def _simplify_and(a, b):
    if a=="false" or b=="false": return "false"
    if a=="true": return b
    if b=="true" or a==b: return a
    return f"{f'({a})' if ' || ' in a else a} && {f'({b})' if ' || ' in b else b}"

def _simplify_or(terms):
    cl = []
    for t in terms:
        if t=="true": return "true"
        if t!="false" and t not in cl: cl.append(t)
    return "false" if not cl else (cl[0] if len(cl)==1 else " || ".join(f"({t})" if " && " in t else t for t in cl))

def _cpp_contact_expr(var):
    v = var.strip()
    return "false" if not v else (f"{v}.Q" if v.upper().startswith(("T","C")) else v)

def _merge_column_nodes(rung, col_k, raw):
    parent = list(range(rung.rows))
    def find(i):
        while parent[i]!=i: parent[i]=parent[parent[i]]; i=parent[i]
        return i
    for r in range(rung.rows-1):
        if rung.v_wires[r][col_k]:
            ri, rj = find(r), find(r+1)
            if ri!=rj: parent[rj]=ri
    groups: Dict[int, List[int]] = {}
    for r in range(rung.rows): groups.setdefault(find(r),[]).append(r)
    merged = ["false"]*rung.rows
    for rg in groups.values():
        expr = _simplify_or([raw[r] for r in rg])
        for r in rg: merged[r] = expr
    return merged

def validate_project(project: PLCProject) -> List[str]:
    warnings, coil_counts, coil_out, hw_out, def_tc, used_tc = [], {}, set(), set(), set(), set()
    for idx, rung in enumerate(project.rungs, 1):
        rc = _merge_column_nodes(rung, 0, ["true"]+["false"]*(rung.rows-1))
        for r in range(rung.rows):
            if rc[r]=="false" and rung.cells[r][0].elem_type!="EMPTY": warnings.append(f"Rung {idx}, hàng {r+1}: Phần tử cột đầu chưa nối nguồn trái.")
        for r in range(rung.rows):
            for c in range(rung.cols):
                cell = rung.cells[r][c]; et, var = cell.elem_type, cell.var.strip()
                if et in ("NO","NC","COIL","SET","RESET","ALT","TON","TOF","CTU","MATH","SCALE","CMP","PWM","PLSY","PLSR") and not var:
                    warnings.append(f"Rung {idx} ({r+1},{c+1}): {et} chưa nhập biến."); continue
                if et in ("NO","NC"):
                    if var.upper().startswith("X") and var not in project.config.inputs: warnings.append(f"Rung {idx}: '{var}' chưa gán chân.")
                    if var.upper().startswith(("T","C")): used_tc.add(var)
                elif et in ("COIL","SET","RESET","ALT"):
                    if var.upper().startswith("Y"):
                        coil_out.add(var)
                        if var not in project.config.outputs: warnings.append(f"Rung {idx}: '{var}' chưa gán chân.")
                    if et=="COIL": coil_counts[var] = coil_counts.get(var,0)+1
                elif et in ("TON","TOF","CTU"):
                    def_tc.add(var)
                    if cell.param<=0: warnings.append(f"Rung {idx}: {et} '{var}' đặt <= 0.")
                elif et in ("PWM","PLSY","PLSR"):
                    hw_out.add(var)
                    if var not in project.config.outputs: warnings.append(f"Rung {idx}: Chân {et} '{var}' chưa gán Ngõ ra.")
                    if et=="PLSR" and cell.op.strip():
                        hw_out.add(cell.op.strip())
                        if cell.op.strip() not in project.config.outputs: warnings.append(f"Rung {idx}: DIR '{cell.op.strip()}' chưa gán.")
                elif et in ("CMP","MATH","SCALE"):
                    for tok in ((var,cell.src1) if et in ("CMP","SCALE") else (var,cell.src1,cell.src2)):
                        _, reg = _parse_operand(tok)
                        if reg and reg.upper().startswith("AI") and reg not in project.config.analogs: warnings.append(f"Rung {idx}: Analog '{reg}' chưa gán chân.")
    for var, cnt in coil_counts.items():
        if cnt>1: warnings.append(f"Double Coil: '({var})' xuất hiện {cnt} lần.")
    for y in hw_out & coil_out: warnings.append(f"Xung đột chân '{y}': Vừa dùng PWM/PLSY/PLSR vừa dùng COIL.")
    for tc in used_tc - def_tc: warnings.append(f"Tiếp điểm '{tc}' chưa có khối TON/TOF/CTU.")
    if project.config.online_mon_enabled:
        for d in (project.config.inputs, project.config.outputs):
            for k, p in d.items():
                if p.strip() in ("0","1"): warnings.append(f"Trùng Serial: '{k}' dùng chân {p} (RX/TX).")
    if project.hmi.enabled:
        lp = {p.strip().upper(): k for d in (project.config.inputs, project.config.analogs, project.config.outputs) for k, p in d.items()}
        for hn, hp in {"TFT_CS":project.hmi.pin_cs,"TFT_DC":project.hmi.pin_dc,"TFT_RST":project.hmi.pin_rst,"UP":project.hmi.btn_up,"DOWN":project.hmi.btn_down,"OK":project.hmi.btn_ok,"BACK":project.hmi.btn_back}.items():
            if hp.strip().upper() in lp: warnings.append(f"Trùng chân '{hp}': {lp[hp.strip().upper()]} và HMI ({hn}).")
    return warnings

def transpile_to_cpp(project: PLCProject) -> Tuple[str, List[str]]:
    warnings = validate_project(project)
    inputs_used, analogs_used, outputs_used = set(project.config.inputs), set(project.config.analogs), set(project.config.outputs)
    bit_markers, data_regs, ton_def, tof_def, ctu_def, pulse_blocks, pwm_pins = set(), set(), {}, {}, {}, [], set()

    for rung in project.rungs:
        for row in rung.cells:
            for cell in row:
                if cell.elem_type=="CTU" and cell.var.strip(): ctu_def[cell.var.strip()] = max(1, int(cell.param))
    ctu_names = set(ctu_def)

    for r_idx, rung in enumerate(project.rungs, 1):
        for r in range(rung.rows):
            for c in range(rung.cols):
                cell = rung.cells[r][c]; et, v = cell.elem_type, cell.var.strip()
                if not v and et not in ("EMPTY","WIRE","R_TRIG","F_TRIG"): continue
                if et in ("NO","NC","COIL","SET","RESET","ALT"):
                    vu = v.upper()
                    if vu.startswith("X"): inputs_used.add(v)
                    elif vu.startswith("Y"): outputs_used.add(v)
                    elif vu.startswith("T"):
                        if v not in tof_def: ton_def.setdefault(v, 1000)
                    elif vu.startswith("C"): ctu_def.setdefault(v, 10)
                    else: bit_markers.add(v)
                elif et=="TON": ton_def[v] = max(1, int(cell.param))
                elif et=="TOF": tof_def[v] = max(1, int(cell.param))
                elif et in ("MATH","SCALE"):
                    data_regs.add(v)
                    for tok in ((cell.src1,) if et=="SCALE" else ((cell.src1,)+((cell.src2,) if cell.op!="MOV" else ()))):
                        _, reg = _parse_operand(tok, ctu_names)
                        if reg: data_regs.add(reg)
                elif et=="CMP":
                    for tok in (v, cell.src1):
                        _, reg = _parse_operand(tok, ctu_names)
                        if reg: data_regs.add(reg)
                elif et=="PWM":
                    outputs_used.add(v); pwm_pins.add(v)
                    _, rd = _parse_operand(cell.src1, ctu_names)
                    if rd: data_regs.add(rd)
                elif et in ("PLSY","PLSR"):
                    outputs_used.add(v); dpin = cell.op.strip() if et=="PLSR" else ""
                    if dpin: outputs_used.add(dpin)
                    pulse_blocks.append((f"plsy_r{r_idx}_{r}_{c}", v, dpin, max(0,int(cell.param)), et=="PLSR"))
                    for tok in (cell.src1, cell.src2):
                        _, reg = _parse_operand(tok, ctu_names)
                        if reg: data_regs.add(reg)

    hmi_pulse_vars, uses_italic, uses_bold_italic, uses_icons, uses_gauge = set(), False, False, False, False
    if project.hmi.enabled:
        for p in project.hmi.pages:
            for w in p.widgets:
                if w.italic: uses_italic = True; uses_bold_italic = uses_bold_italic or w.bold
                if w.icon != "NONE": uses_icons = True
                if w.wtype == "GAUGE": uses_gauge = True
                wv = w.var.strip()
                if not wv: continue
                wvu = wv.upper()
                if w.wtype in ("LAMP","BTN","SWITCH_TEXT","ICON"):
                    if wvu.startswith("X"): inputs_used.add(wv)
                    elif wvu.startswith("Y"): outputs_used.add(wv)
                    elif not wvu.startswith(("T","C")): bit_markers.add(wv)
                    if w.wtype=="BTN" and w.action=="PULSE": hmi_pulse_vars.add(wv)
                elif w.wtype in ("NUM_DISP","NUM_EDIT","BAR","GAUGE","CHART"):
                    if not wvu.startswith(("AI","T","C")): data_regs.add(wv)

    data_regs -= (analogs_used | inputs_used | outputs_used | bit_markers)
    retentive_list = list(dict.fromkeys([t.strip() for t in project.config.retentive_regs.split(",") if t.strip() in data_regs])) if project.config.retentive_enabled else []
    hw_pins = pwm_pins | {p for _,p,_,_,_ in pulse_blocks} | {d for _,_,d,_,_ in pulse_blocks if d}
    is_esp32 = ("esp32" in project.config.fqbn.lower())

    L = [f"// TARGET: {project.config.mcu_name} ({project.config.fqbn})", "#include <Arduino.h>"]
    if uses_gauge: L.append("#include <math.h>")
    if retentive_list: L.append("#include <Preferences.h>" if is_esp32 else "#include <EEPROM.h>")
    if project.hmi.enabled:
        prof = TFT_PROFILES.get(project.hmi.driver, TFT_PROFILES["ILI9341 (320x240)"])
        L += ["#include <SPI.h>", "#include <Adafruit_GFX.h>", f"#include <{prof['header']}>"]
        if uses_italic: L.append("#include <Fonts/FreeSansOblique9pt7b.h>")
        if uses_bold_italic: L.append("#include <Fonts/FreeSansBoldOblique9pt7b.h>")
    L.append("")

    if ton_def: L += ["struct TimerTON{ unsigned long st,pt; bool pi,Q; TimerTON(unsigned long p):st(0),pt(p),pi(false),Q(false){} bool update(bool in,unsigned long n){if(in){if(!pi)st=n;if(!Q&&(unsigned long)(n-st)>=pt)Q=true;}else Q=false;pi=in;return Q;} void reset(){Q=false;pi=false;} };\n"]
    if tof_def: L += ["struct TimerTOF{ unsigned long st,pt; bool pi,Q; TimerTOF(unsigned long p):st(0),pt(p),pi(false),Q(false){} bool update(bool in,unsigned long n){if(in)Q=true;else{if(pi)st=n;if(Q&&(unsigned long)(n-st)>=pt)Q=false;}pi=in;return Q;} void reset(){Q=false;pi=false;} };\n"]
    if ctu_def: L += ["struct CounterCTU{ long pv,cv; bool pi,Q; CounterCTU(long p):pv(p),cv(0),pi(false),Q(false){} bool update(bool in){if(in&&!pi)cv++;pi=in;Q=(cv>=pv);return Q;} void reset(){cv=0;Q=false;} };\n"]
    if pulse_blocks:
        L += ["struct PulseGen{ uint8_t pin,dp; unsigned long ams,lt,sm; bool ir,ac,ps,dn; long sent,tgt,tf; PulseGen(uint8_t p,uint8_t d,unsigned long a,bool r):pin(p),dp(d),ams(a),lt(0),sm(0),ir(r),ac(false),ps(false),dn(false),sent(0),tgt(0),tf(1000){}",
              "    void setCommand(bool en,long f,long c,unsigned long nm){if(!en){if(ac||ps)digitalWrite(pin,LOW);ac=false;ps=false;dn=false;sent=0;return;}if(dp!=255)digitalWrite(dp,(c<0)?HIGH:LOW);tf=(f<1)?0:f;tgt=(c<0)?-c:c;if(!ac){ac=true;dn=false;sent=0;ps=false;sm=nm;lt=micros();}}",
              "    void service(unsigned long nu,unsigned long nm){if(!ac||dn||tf<=0)return;if(tgt>0&&sent>=tgt){dn=true;ps=false;digitalWrite(pin,LOW);return;}long cf=tf;if(ir&&ams>0){unsigned long el=nm-sm;long mf=max(50L,tf/8);if(el<ams)cf=mf+(long)((double)(tf-mf)*el/ams);if(tgt>0){long dcp=max(10L,(long)(tf*(ams/2000.0))),rm=tgt-sent;if(rm<dcp)cf=min(cf,mf+(long)((double)(tf-mf)*rm/dcp));}}unsigned long hp=500000UL/(unsigned long)max(1L,cf);if(hp<10UL)hp=10UL;if((unsigned long)(nu-lt)>=hp){lt=nu;ps=!ps;digitalWrite(pin,ps?HIGH:LOW);if(!ps){sent++;if(tgt>0&&sent>=tgt)dn=true;}}} };\n"]

    for x in sorted(project.config.inputs, key=_natural_sort_key): L.append(f"#define PIN_{x} {project.config.inputs[x]}")
    for a in sorted(project.config.analogs, key=_natural_sort_key): L.append(f"#define PIN_{a} {project.config.analogs[a]}")
    for y in sorted(project.config.outputs, key=_natural_sort_key): L.append(f"#define PIN_{y} {project.config.outputs[y]}")
    if project.hmi.enabled:
        L += [f"#define TFT_CS {project.hmi.pin_cs}", f"#define TFT_DC {project.hmi.pin_dc}", f"#define TFT_RST {project.hmi.pin_rst}",
              f"#define HMI_BTN_UP {project.hmi.btn_up}", f"#define HMI_BTN_DOWN {project.hmi.btn_down}", f"#define HMI_BTN_OK {project.hmi.btn_ok}", f"#define HMI_BTN_BACK {project.hmi.btn_back}"]
    L.append("")

    for x in sorted(inputs_used, key=_natural_sort_key): L.append(f"bool {x}=false;")
    for y in sorted(outputs_used, key=_natural_sort_key): L.append(f"bool {y}=false;")
    for m in sorted(bit_markers, key=_natural_sort_key): L.append(f"bool {m}=false;")
    for a in sorted(analogs_used, key=_natural_sort_key): L.append(f"long {a}=0;")
    for d in sorted(data_regs, key=_natural_sort_key): L.append(f"long {d}=0;")
    for t, pt in sorted(ton_def.items(), key=lambda kv: _natural_sort_key(kv[0])): L.append(f"TimerTON {t}({pt}UL);")
    for t, pt in sorted(tof_def.items(), key=lambda kv: _natural_sort_key(kv[0])): L.append(f"TimerTOF {t}({pt}UL);")
    for cn, pv in sorted(ctu_def.items(), key=lambda kv: _natural_sort_key(kv[0])): L.append(f"CounterCTU {cn}({pv}L);")
    for pid, pvar, dvar, ams, is_ramp in pulse_blocks:
        L.append(f"PulseGen {pid}({f'PIN_{pvar}' if pvar in project.config.outputs else '0'},{f'PIN_{dvar}' if dvar in project.config.outputs else '255'},{ams}UL,{'true' if is_ramp else 'false'});")
    for pv in sorted(hmi_pulse_vars, key=_natural_sort_key): L.append(f"bool _hmiPulse_{pv}=false;")
    L.append("")

    if retentive_list:
        for rn in retentive_list: L.append(f"long _retPrev_{rn}=0;")
        L.append("unsigned long lastRetSave=0;")
        if is_esp32:
            L += ["Preferences plcPrefs;", 'void loadRetentive(){plcPrefs.begin("plc_ret",false);if(plcPrefs.getUInt("magic",0)==0x5A3CU){'] + [f'    {rn}=plcPrefs.getLong("{rn}",0);_retPrev_{rn}={rn};' for rn in retentive_list] + ["}}"]
            L += ["void saveRetentive(bool f,unsigned long n){if(!f&&(unsigned long)(n-lastRetSave)<2000UL)return;bool c=false;"] + [f"    if({rn}!=_retPrev_{rn})c=true;" for rn in retentive_list] + ['    if(!c)return;lastRetSave=n;plcPrefs.putUInt("magic",0x5A3CU);'] + [f'    plcPrefs.putLong("{rn}",{rn});_retPrev_{rn}={rn};' for rn in retentive_list] + ["}\n"]
        else:
            L += ["void loadRetentive(){uint16_t m=0;EEPROM.get(0,m);if(m==0x5A3CU){"] + [f"    EEPROM.get({4+i*4},{rn});_retPrev_{rn}={rn};" for i,rn in enumerate(retentive_list)] + ["}}"]
            L += ["void saveRetentive(bool f,unsigned long n){if(!f&&(unsigned long)(n-lastRetSave)<2000UL)return;bool c=false;"] + [f"    if({rn}!=_retPrev_{rn})c=true;" for rn in retentive_list] + ["    if(!c)return;lastRetSave=n;uint16_t m=0x5A3CU;EEPROM.put(0,m);"] + [f"    EEPROM.put({4+i*4},{rn});_retPrev_{rn}={rn};" for i,rn in enumerate(retentive_list)] + ["}\n"]

    if project.hmi.enabled:
        prof = TFT_PROFILES.get(project.hmi.driver, TFT_PROFILES["ILI9341 (320x240)"])
        L += [f"{prof['cls']} tft={prof['cls']}(TFT_CS,TFT_DC,TFT_RST);",
              "int hmiPage=0,hmiCursor=0;bool hmiEditing=false,hmiNeedFullRedraw=true;unsigned long lastHmiDraw=0;",
              "struct HmiKey{uint8_t p;bool st,lr;unsigned long lc;HmiKey(uint8_t pin):p(pin),st(false),lr(false),lc(0){} bool pressed(unsigned long n){bool r=(digitalRead(p)==LOW);if(r!=lr){lc=n;lr=r;}if((unsigned long)(n-lc)>=30&&r!=st){st=r;if(st)return true;}return false;}};",
              "HmiKey keyUp(HMI_BTN_UP),keyDown(HMI_BTN_DOWN),keyOk(HMI_BTN_OK),keyBack(HMI_BTN_BACK);"]
        for fn, at in [("drawStyledText","const char*"),("drawStyledTextF","const __FlashStringHelper*")]:
            L.append(f"void {fn}(int x,int y,{at} t,uint8_t s,uint16_t fg,bool b,bool it){{tft.setTextColor(fg);")
            if uses_italic: L.append("    if(it){tft.setFont(" + ("b?&FreeSansBoldOblique9pt7b:&FreeSansOblique9pt7b" if uses_bold_italic else "&FreeSansOblique9pt7b") + ");tft.setTextSize(1);tft.setCursor(x,y+13);tft.print(t);tft.setFont(NULL);return;}")
            L.append("    tft.setFont(NULL);tft.setTextSize(s);tft.setCursor(x,y);tft.print(t);if(b){tft.setCursor(x+1,y);tft.print(t);} }")
        if uses_icons:
            L += ["void drawHmiIcon(int x,int y,int id,uint16_t col){switch(id){",
                  "    case 1:tft.drawCircle(x+8,y+9,5,col);tft.drawLine(x+8,y+2,x+8,y+8,col);break;case 2:tft.fillTriangle(x+3,y+2,x+3,y+14,x+14,y+8,col);break;",
                  "    case 3:tft.fillRect(x+3,y+3,10,10,col);break;case 4:tft.fillRect(x+3,y+2,4,12,col);tft.fillRect(x+9,y+2,4,12,col);break;",
                  "    case 5:tft.drawCircle(x+8,y+8,3,col);tft.drawCircle(x+8,y+8,6,col);tft.drawLine(x+8,y+1,x+8,y+15,col);tft.drawLine(x+1,y+8,x+15,y+8,col);break;",
                  '    case 6:tft.drawCircle(x+8,y+8,7,col);tft.setFont(NULL);tft.setTextSize(1);tft.setTextColor(col);tft.setCursor(x+6,y+5);tft.print(F("M"));break;',
                  "    case 7:tft.drawCircle(x+8,y+8,6,col);tft.fillTriangle(x+6,y+4,x+13,y+8,x+6,y+12,col);break;case 8:tft.drawRect(x+6,y+2,4,9,col);tft.fillCircle(x+8,y+12,3,col);break;",
                  "    case 9:tft.drawTriangle(x+8,y+2,x+2,y+14,x+14,y+14,col);tft.drawLine(x+8,y+6,x+8,y+10,col);tft.drawPixel(x+8,y+12,col);break;",
                  "    case 10:tft.fillTriangle(x+9,y+1,x+3,y+9,x+9,y+9,col);tft.fillTriangle(x+7,y+7,x+13,y+7,x+7,y+15,col);break;",
                  "    case 11:tft.fillTriangle(x+8,y+3,x+2,y+13,x+14,y+13,col);break;case 12:tft.fillTriangle(x+2,y+3,x+14,y+3,x+8,y+13,col);break;",
                  "    case 13:tft.fillTriangle(x+3,y+8,x+13,y+2,x+13,y+14,col);break;case 14:tft.fillTriangle(x+13,y+8,x+3,y+2,x+3,y+14,col);break;",
                  "    case 15:tft.drawTriangle(x+8,y+2,x+2,y+8,x+14,y+8,col);tft.drawRect(x+4,y+8,8,6,col);break;case 16:tft.drawLine(x+2,y+8,x+6,y+13,col);tft.drawLine(x+6,y+13,x+14,y+3,col);break;}}"]
        L.append("int getHmiItemCount(int pg){switch(pg){" + " ".join(f"case {pi}:return {sum(1 for w in pg.widgets if w.wtype in ('NUM_EDIT','BTN'))};" for pi,pg in enumerate(project.hmi.pages)) + "default:return 0;}}")
        L += ["void handleHmiButtons(unsigned long now){bool u=keyUp.pressed(now),d=keyDown.pressed(now),o=keyOk.pressed(now),b=keyBack.pressed(now);int cnt=getHmiItemCount(hmiPage);",
              "    if(b){if(hmiEditing){hmiEditing=false;" + ("saveRetentive(true,now);" if retentive_list else "") + "}else if(hmiPage!=0){hmiPage=0;hmiCursor=0;hmiEditing=false;hmiNeedFullRedraw=true;}}",
              "    if(!hmiEditing&&cnt>0){if(u)hmiCursor=(hmiCursor-1+cnt)%cnt;if(d)hmiCursor=(hmiCursor+1)%cnt;}if(cnt==0)return;switch(hmiPage){"]
        for pi, pg in enumerate(project.hmi.pages):
            inters = [w for w in pg.widgets if w.wtype in ("NUM_EDIT","BTN")]
            if not inters: continue
            L.append(f"    case {pi}:switch(hmiCursor){{")
            for ki, w in enumerate(inters):
                L.append(f"        case {ki}:")
                if w.wtype=="NUM_EDIT" and w.var.strip():
                    v = w.var.strip()
                    L.append("            if(o){hmiEditing=!hmiEditing;" + ("if(!hmiEditing)saveRetentive(true,now);" if retentive_list else "") + "}")
                    L.append(f"            if(hmiEditing&&u){{{v}+={w.step};if({v}>{w.max_val}){v}={w.max_val};}}if(hmiEditing&&d){{{v}-={w.step};if({v}<{w.min_val}){v}={w.min_val};}}")
                elif w.wtype=="BTN":
                    if w.action=="GOTO_PAGE": tp=max(0,min(len(project.hmi.pages)-1,w.target_page)); L.append(f"            if(o){{hmiPage={tp};hmiCursor=0;hmiEditing=false;hmiNeedFullRedraw=true;}}")
                    elif w.var.strip(): v=w.var.strip(); L.append(f"            if(o){{{v}=true;_hmiPulse_{v}=true;}}" if w.action=="PULSE" else f"            if(o){{{v}=!{v};}}")
                L.append("            break;")
            L.append("    }break;")
        L.append("}}")
        L.append("void renderHmiTft(){switch(hmiPage){")
        for pi, pg in enumerate(project.hmi.pages):
            p_bg = _hex_to_rgb565(pg.bg_color); L.append(f"    case {pi}:{{if(hmiNeedFullRedraw)tft.fillScreen({p_bg});"); ii = 0
            for wi, w in enumerate(pg.widgets):
                fg, bg, lc, oc, uc = _hex_to_rgb565(w.fg_color), _hex_to_rgb565(w.bg_color), _c_str(w.text), _c_str(w.text_off), _c_str(w.unit)
                sz, bf, ifl = max(1,min(3,int(w.font_size))), ("true" if w.bold else "false"), ("true" if w.italic else "false")
                iid = HMI_ICONS.index(w.icon) if w.icon in HMI_ICONS else 0; txo = 20 if iid>0 else 0
                def _ax(t, x0, wd, off=0):
                    tw = len(t)*6*sz
                    if w.align=="CENTER": return x0+max(4,off+(wd-off-tw)//2)
                    if w.align=="RIGHT": return x0+max(4,wd-tw-5)
                    return x0+6+off
                if w.wtype=="RECT": L.append(f"        if(hmiNeedFullRedraw){{tft.fillRect({w.x},{w.y},{w.w},{w.h},{bg});tft.drawRect({w.x},{w.y},{w.w},{w.h},{fg});}}")
                elif w.wtype=="LABEL": L.append(f'        if(hmiNeedFullRedraw){{{"drawHmiIcon("+str(w.x)+","+str(w.y)+","+str(iid)+","+fg+");" if iid>0 else ""}drawStyledTextF({w.x+txo},{w.y+3},F("{lc}"),{sz},{fg},{bf},{ifl});}}')
                elif w.wtype=="ICON":
                    if w.var.strip(): v=w.var.strip(); L.append(f"        static int8_t pi_{pi}_{wi}=-1;int8_t ci_{pi}_{wi}=({v}?1:0);if(hmiNeedFullRedraw||pi_{pi}_{wi}!=ci_{pi}_{wi}){{pi_{pi}_{wi}=ci_{pi}_{wi};tft.fillRect({w.x},{w.y},18,18,{p_bg});drawHmiIcon({w.x},{w.y},{iid},ci_{pi}_{wi}?{fg}:{bg});}}")
                    else: L.append(f"        if(hmiNeedFullRedraw)drawHmiIcon({w.x},{w.y},{iid},{fg});")
                elif w.wtype=="LAMP" and w.var.strip():
                    v=w.var.strip(); L.append(f'        static int8_t p_{pi}_{wi}=-1;int8_t c_{pi}_{wi}=({v}?1:0);if(hmiNeedFullRedraw||p_{pi}_{wi}!=c_{pi}_{wi}){{p_{pi}_{wi}=c_{pi}_{wi};tft.fillCircle({w.x+8},{w.y+8},7,c_{pi}_{wi}?{fg}:{bg});tft.drawCircle({w.x+8},{w.y+8},7,0xFFFF);drawStyledTextF({w.x+20},{w.y+4},F("{lc}"),{sz},0xFFFF,{bf},{ifl});}}')
                elif w.wtype=="SWITCH_TEXT" and w.var.strip():
                    v=w.var.strip(); ax1, ax2 = _ax(w.text,w.x,w.w), _ax(w.text_off,w.x,w.w)
                    L.append(f'        static int8_t ps_{pi}_{wi}=-1;int8_t cs_{pi}_{wi}=({v}?1:0);if(hmiNeedFullRedraw||ps_{pi}_{wi}!=cs_{pi}_{wi}){{ps_{pi}_{wi}=cs_{pi}_{wi};tft.fillRect({w.x},{w.y},{w.w},{w.h},cs_{pi}_{wi}?{fg}:{bg});if(cs_{pi}_{wi})drawStyledTextF({ax1},{w.y+max(2,(w.h-8*sz)//2)},F("{lc}"),{sz},0x0000,{bf},{ifl});else drawStyledTextF({ax2},{w.y+max(2,(w.h-8*sz)//2)},F("{oc}"),{sz},0x0000,{bf},{ifl});}}')
                elif w.wtype=="NUM_DISP" and w.var.strip():
                    ve,_=_parse_operand(w.var.strip(),ctu_names); L.append(f'        static long p_{pi}_{wi}=-999999L;if(hmiNeedFullRedraw||p_{pi}_{wi}!=(long)({ve})){{p_{pi}_{wi}=(long)({ve});char b[40];snprintf(b,40,"{lc}: %ld {uc}",p_{pi}_{wi});tft.fillRect({w.x},{w.y},{w.w},{w.h},{bg});drawStyledText({w.x+4},{w.y+max(2,(w.h-8*sz)//2)},b,{sz},{fg},{bf},{ifl});}}')
                elif w.wtype=="NUM_EDIT" and w.var.strip():
                    v=w.var.strip(); L.append(f'        static long pv_{pi}_{wi}=-999999L;static int8_t pf_{pi}_{wi}=-1;int8_t cf_{pi}_{wi}=(hmiCursor=={ii})?(hmiEditing?2:1):0;if(hmiNeedFullRedraw||pv_{pi}_{wi}!=(long){v}||pf_{pi}_{wi}!=cf_{pi}_{wi}){{pv_{pi}_{wi}=(long){v};pf_{pi}_{wi}=cf_{pi}_{wi};uint16_t bc=(cf_{pi}_{wi}==2)?0xF800:((cf_{pi}_{wi}==1)?0xFFE0:0x7BEF);char b[40];snprintf(b,40,"{lc}: %ld {uc}",(long){v});tft.fillRect({w.x},{w.y},{w.w},{w.h},{bg});tft.drawRect({w.x},{w.y},{w.w},{w.h},bc);drawStyledText({w.x+5},{w.y+max(2,(w.h-8*sz)//2)},b,{sz},{fg},{bf},{ifl});}}'); ii += 1
                elif w.wtype=="BAR" and w.var.strip():
                    ve,_=_parse_operand(w.var.strip(),ctu_names); sp=max(1,w.max_val-w.min_val)
                    L.append(f"        static long pb_{pi}_{wi}=-999999L;if(hmiNeedFullRedraw||pb_{pi}_{wi}!=(long)({ve})){{pb_{pi}_{wi}=(long)({ve});long cl=pb_{pi}_{wi};if(cl<{w.min_val})cl={w.min_val};if(cl>{w.max_val})cl={w.max_val};int fw=(int)((double)(cl-{w.min_val})*({w.w}-4)/{sp}.0);tft.fillRect({w.x},{w.y},{w.w},{w.h},{bg});tft.drawRect({w.x},{w.y},{w.w},{w.h},0xFFFF);if(fw>0)tft.fillRect({w.x+2},{w.y+2},fw,{w.h-4},{fg});}}")
                elif w.wtype=="GAUGE" and w.var.strip():
                    ve,_=_parse_operand(w.var.strip(),ctu_names); gw,gh=max(64,w.w),max(52,w.h); sp,cx,cy,rad=max(1,w.max_val-w.min_val),w.x+gw//2,w.y+int(gh*0.65),max(16,min(gw//2-8,int(gh*0.52))); nl=max(10,rad-6)
                    L.append(f'        static long pg_{pi}_{wi}=-999999L;if(hmiNeedFullRedraw){{tft.fillRect({w.x},{w.y},{gw},{gh},{bg});tft.drawRect({w.x},{w.y},{gw},{gh},0x7BEF);tft.drawCircle({cx},{cy},{rad},0xFFFF);tft.fillRect({w.x+1},{cy+2},{gw-2},{gh-(cy-w.y)-3},{bg});}}if(hmiNeedFullRedraw||pg_{pi}_{wi}!=(long)({ve})){{if(!hmiNeedFullRedraw){{long oc=pg_{pi}_{wi};if(oc<{w.min_val})oc={w.min_val};if(oc>{w.max_val})oc={w.max_val};float oa=3.14159f-((float)(oc-{w.min_val})/{sp}.0f)*3.14159f;tft.drawLine({cx},{cy},{cx}+(int)({nl}*cos(oa)),{cy}-(int)({nl}*sin(oa)),{bg});}}pg_{pi}_{wi}=(long)({ve});long nc=pg_{pi}_{wi};if(nc<{w.min_val})nc={w.min_val};if(nc>{w.max_val})nc={w.max_val};float na=3.14159f-((float)(nc-{w.min_val})/{sp}.0f)*3.14159f;tft.drawLine({cx},{cy},{cx}+(int)({nl}*cos(na)),{cy}-(int)({nl}*sin(na)),{fg});tft.fillCircle({cx},{cy},3,0xFFFF);char gb[16];snprintf(gb,16,"%ld",pg_{pi}_{wi});tft.fillRect({w.x+4},{cy+5},{gw-8},12,{bg});drawStyledText({cx-16},{cy+6},gb,1,0xFFFF,true,false);}}')
                elif w.wtype=="CHART" and w.var.strip():
                    ve,_=_parse_operand(w.var.strip(),ctu_names); sp,pts=max(1,w.max_val-w.min_val),max(10,min(50,w.w//6))
                    L.append(f"        static int16_t ch_{pi}_{wi}[{pts}];static bool chi_{pi}_{wi}=false;if(!chi_{pi}_{wi}){{for(int i=0;i<{pts};i++)ch_{pi}_{wi}[i]={w.y+w.h-3};chi_{pi}_{wi}=true;}}for(int i=0;i<{pts-1};i++)ch_{pi}_{wi}[i]=ch_{pi}_{wi}[i+1];long cv=(long)({ve});if(cv<{w.min_val})cv={w.min_val};if(cv>{w.max_val})cv={w.max_val};ch_{pi}_{wi}[{pts-1}]={w.y+w.h-3}-(int)((double)(cv-{w.min_val})*({w.h-6})/{sp}.0);tft.fillRect({w.x},{w.y},{w.w},{w.h},{bg});tft.drawRect({w.x},{w.y},{w.w},{w.h},0x7BEF);for(int i=0;i<{pts-1};i++)tft.drawLine({w.x+2}+i*({w.w-4})/{pts-1},ch_{pi}_{wi}[i],{w.x+2}+(i+1)*({w.w-4})/{pts-1},ch_{pi}_{wi}[i+1],{fg});")
                elif w.wtype=="BTN":
                    se=f"({w.var.strip()}?1:0)" if (w.action!="GOTO_PAGE" and w.var.strip()) else "0"; bx=_ax(w.text,w.x,w.w,txo)
                    L.append(f'        static int8_t ps_{pi}_{wi}=-1,pf_{pi}_{wi}=-1;int8_t cs_{pi}_{wi}={se},cf_{pi}_{wi}=(hmiCursor=={ii})?1:0;if(hmiNeedFullRedraw||ps_{pi}_{wi}!=cs_{pi}_{wi}||pf_{pi}_{wi}!=cf_{pi}_{wi}){{ps_{pi}_{wi}=cs_{pi}_{wi};pf_{pi}_{wi}=cf_{pi}_{wi};uint16_t bbg=cs_{pi}_{wi}?0x07E0:{bg},bfg=cs_{pi}_{wi}?0x0000:{fg};tft.fillRect({w.x},{w.y},{w.w},{w.h},bbg);tft.drawRect({w.x},{w.y},{w.w},{w.h},cf_{pi}_{wi}?0xFFE0:0xFFFF);{"drawHmiIcon("+str(w.x+4)+","+str(w.y+(w.h-16)//2)+","+str(iid)+",bfg);" if iid>0 else ""}drawStyledTextF({bx},{w.y+max(3,(w.h-8*sz)//2)},F("{lc}"),{sz},bfg,{bf},{ifl});}}'); ii += 1
            L.append("        break;}")
        L.append("}hmiNeedFullRedraw=false;}\n")

    L.append("void setup(){")
    if project.config.online_mon_enabled: L.append("    Serial.begin(115200);")
    if retentive_list: L.append("    loadRetentive();")
    in_m = "INPUT_PULLUP" if project.config.input_active_low else "INPUT"
    for x in sorted(project.config.inputs, key=_natural_sort_key): L.append(f"    pinMode(PIN_{x},{in_m});")
    for y in sorted(project.config.outputs, key=_natural_sort_key): L.append(f"    pinMode(PIN_{y},OUTPUT);digitalWrite(PIN_{y},LOW);")
    if project.hmi.enabled:
        L += ["    pinMode(HMI_BTN_UP,INPUT_PULLUP);pinMode(HMI_BTN_DOWN,INPUT_PULLUP);pinMode(HMI_BTN_OK,INPUT_PULLUP);pinMode(HMI_BTN_BACK,INPUT_PULLUP);",
              "    tft.initR(INITR_BLACKTAB);tft.setRotation(1);" if "ST7735" in project.hmi.driver else ("    tft.init(240,240);" if "ST7789" in project.hmi.driver else "    tft.begin();tft.setRotation(1);"), "    tft.fillScreen(0x0000);"]
    L += ["}\nvoid readInputs(){"]
    neg = "!" if project.config.input_active_low else ""
    for x in sorted(project.config.inputs, key=_natural_sort_key): L.append(f"    {x}={neg}digitalRead(PIN_{x});")
    for a in sorted(project.config.analogs, key=_natural_sort_key): L.append(f"    {a}=(long)analogRead(PIN_{a});")
    L += ["}\nvoid executeLadder(unsigned long now){"]
    for r_idx, rung in enumerate(project.rungs, 1):
        L += [f"    // Rung {r_idx}" + (f": {_cpp_comment(rung.comment)}" if rung.comment else ""), "    {"]
        ne = _merge_column_nodes(rung, 0, ["true"]+["false"]*(rung.rows-1))
        for c in range(rung.cols):
            raw = ["false"]*rung.rows
            for r in range(rung.rows):
                cell = rung.cells[r][c]; ie, et, var = ne[r], cell.elem_type, cell.var.strip()
                if et=="EMPTY": raw[r]="false"
                elif et=="WIRE": raw[r]=ie
                elif et=="NO": raw[r]=_simplify_and(ie,_cpp_contact_expr(var))
                elif et=="NC": raw[r]=_simplify_and(ie,f"!{_cpp_contact_expr(var)}")
                elif et=="R_TRIG": ev=f"rt_{r_idx}_{r}_{c}"; L.append(f"        static bool {ev}=false;bool {ev}_b={ie};bool {ev}_o=({ev}_b&&!{ev});{ev}={ev}_b;"); raw[r]=f"{ev}_o"
                elif et=="F_TRIG": ev=f"ft_{r_idx}_{r}_{c}"; L.append(f"        static bool {ev}=false;bool {ev}_b={ie};bool {ev}_o=(!{ev}_b&&{ev});{ev}={ev}_b;"); raw[r]=f"{ev}_o"
                elif et=="CMP" and var: lv,_=_parse_operand(var,ctu_names); rv,_=_parse_operand(cell.src1,ctu_names); raw[r]=_simplify_and(ie,f"((long)({lv}){cell.op if cell.op in ('==','!=','>','>=','<','<=') else '=='}(long)({rv}))")
                elif et in ("TON","TOF") and var: tv=f"{var}_r{r_idx}_{r}_{c}"; L.append(f"        bool {tv}={var}.update({ie},now);"); raw[r]=tv
                elif et=="CTU" and var: tv=f"{var}_r{r_idx}_{r}_{c}"; L.append(f"        bool {tv}={var}.update({ie});"); raw[r]=tv
                elif et=="SCALE" and var:
                    sr,_=_parse_operand(cell.src1,ctu_names); imn,imx,omn,omx=_parse_scale(cell.src2); sp_i=(imx-imn) if imx!=imn else 1
                    L.append(f"        if({ie}){{long sv=(long)({sr});if(sv<{min(imn,imx)})sv={min(imn,imx)};if(sv>{max(imn,imx)})sv={max(imn,imx)};{var}={omn}+(long)((double)(sv-{imn})*({omx-omn})/{sp_i}.0);}}"); raw[r]=ie
                elif et=="MATH" and var:
                    s1,_=_parse_operand(cell.src1,ctu_names); s2,_=_parse_operand(cell.src2,ctu_names); mop=cell.op or "MOV"
                    st={"MOV":f"{var}=(long)({s1});","ADD":f"{var}=(long)({s1})+(long)({s2});","SUB":f"{var}=(long)({s1})-(long)({s2});","MUL":f"{var}=(long)({s1})*(long)({s2});","DIV":f"{var}=((long)({s2})!=0)?((long)({s1})/(long)({s2})):0;"}.get(mop,f"{var}=(long)({s1});")
                    if cell.pulse_edge: ev=f"ed_{r_idx}_{r}_{c}"; L.append(f"        static bool {ev}=false;bool {ev}_b={ie};if({ev}_b&&!{ev}){{{st}}}{ev}={ev}_b;")
                    else: L.append(f"        if({ie}){{{st}}}")
                    raw[r]=ie
                elif et=="PWM" and var: de,_=_parse_operand(cell.src1,ctu_names); L.append(f"        analogWrite(PIN_{var},({ie})?constrain((int)({de}),0,255):0);"); raw[r]=ie
                elif et in ("PLSY","PLSR") and var: pid=f"plsy_r{r_idx}_{r}_{c}"; fe,_=_parse_operand(cell.src1,ctu_names); ce,_=_parse_operand(cell.src2,ctu_names); L.append(f"        {pid}.setCommand({ie},(long)({fe}),(long)({ce}),now);"); raw[r]=f"{pid}.dn"
                elif et=="COIL" and var: L.append(f"        {var}={ie};"); raw[r]=ie
                elif et=="SET" and var: L.append(f"        if({ie}){var}=true;"); raw[r]=ie
                elif et=="ALT" and var: ev=f"al_{r_idx}_{r}_{c}"; L.append(f"        static bool {ev}=false;bool {ev}_b={ie};if({ev}_b&&!{ev}){{{var}=!{var};}}{ev}={ev}_b;"); raw[r]=ie
                elif et=="RESET" and var: L.append(f"        if({ie}){var}.reset();" if var in (set(ctu_def)|set(ton_def)|set(tof_def)) else f"        if({ie}){var}=false;"); raw[r]=ie
            for r in range(rung.rows):
                if len(raw[r])>120: wn=f"w_{r}_{c+1}"; L.append(f"        bool {wn}={raw[r]};"); raw[r]=wn
            ne = _merge_column_nodes(rung, c+1, raw)
        L.append("    }")
    for pv in sorted(hmi_pulse_vars, key=_natural_sort_key): L.append(f"    if(_hmiPulse_{pv}){{{pv}=false;_hmiPulse_{pv}=false;}}")
    L += ["}\nvoid writeOutputs(){"] + [f"    digitalWrite(PIN_{y},{y}?HIGH:LOW);" for y in sorted(project.config.outputs, key=_natural_sort_key) if y not in hw_pins] + ["}"]
    if pulse_blocks: L += ["void servicePulses(unsigned long nu,unsigned long nm){"] + [f"    {pid}.service(nu,nm);" for pid,*_ in pulse_blocks] + ["}"]
    if project.config.online_mon_enabled:
        L += ["unsigned long lastMon=0;", 'void sendOnlineStatus(unsigned long n){if((unsigned long)(n-lastMon)<150UL)return;lastMon=n;Serial.print(F("@PLC "));']
        for k in sorted(inputs_used|outputs_used|bit_markers|analogs_used|data_regs, key=_natural_sort_key): L.append(f'    Serial.print(F("{k}="));Serial.print({k});Serial.print(",");')
        for tn in sorted(set(ton_def)|set(tof_def), key=_natural_sort_key): L.append(f'    Serial.print(F("{tn}="));Serial.print({tn}.Q);Serial.print(",");')
        for cn in sorted(ctu_def, key=_natural_sort_key): L.append(f'    Serial.print(F("{cn}="));Serial.print({cn}.cv);Serial.print(",");')
        L += ["    Serial.println();}", "void pollOnlineCmd(){static char ob[40];static uint8_t ol=0;while(Serial.available()>0){char ch=(char)Serial.read();if(ch=='\\n'||ch=='\\r'){if(ol>5){ob[ol]=0;if(strncmp(ob,\"@SET \",5)==0){char* eq=strchr(ob+5,'=');if(eq){*eq=0;char* k=ob+5;long v=atol(eq+1);"]
        for b in sorted(bit_markers|outputs_used, key=_natural_sort_key): L.append(f'    if(strcmp(k,"{b}")==0){b}=(v!=0);')
        for d in sorted(data_regs, key=_natural_sort_key): L.append(f'    if(strcmp(k,"{d}")==0){d}=v;')
        L += ["}}}ol=0;}else if(ol<39)ob[ol++]=ch;}}"]

    L += ["unsigned long lastScan=0;", f"const unsigned long SCAN_INTERVAL_MS={max(1,int(project.config.scan_ms))}UL;", "void loop(){unsigned long now=millis();"]
    if pulse_blocks: L.append("    servicePulses(micros(),now);")
    if project.hmi.enabled: L.append("    handleHmiButtons(now);")
    if project.config.online_mon_enabled: L.append("    pollOnlineCmd();")
    L.append("    if((unsigned long)(now-lastScan)>=SCAN_INTERVAL_MS){lastScan=now;readInputs();executeLadder(now);writeOutputs();}")
    if retentive_list: L.append("    saveRetentive(false,now);")
    if project.hmi.enabled: L.append("    if((unsigned long)(now-lastHmiDraw)>=120UL){lastHmiDraw=now;renderHmiTft();}")
    if project.config.online_mon_enabled: L.append("    sendOnlineStatus(now);")
    L.append("}")
    return "\n".join(L), warnings


# =========================================================
# 2. BO MO PHONG & ARDUINO-CLI / AVRDUDE
# =========================================================
class LadderSimulator:
    def __init__(self): self.reset()
    def reset(self):
        self.inputs, self.analogs, self.outputs, self.bits, self.regs = {}, {}, {}, {}, {}
        self.timers, self.counters, self.edges, self.plsy, self.pwm, self.charts = {}, {}, {}, {}, {}, {}
        self.node_power, self.cell_active, self.hmi_pulse_queue = {}, {}, set()
        self.hmi_page, self.hmi_cursor, self.hmi_editing = 0, 0, False
    def _eval_operand(self, tok):
        t = tok.strip()
        if t in self.counters: return int(self.counters[t]["cv"])
        vs, reg = _parse_operand(t)
        if reg is None: return int(vs)
        if reg in self.analogs: return int(self.analogs[reg])
        if reg in self.inputs: return 1 if self.inputs[reg] else 0
        if reg in self.outputs: return 1 if self.outputs[reg] else 0
        if reg in self.bits: return 1 if self.bits[reg] else 0
        return int(self.regs.get(reg, 0))
    def _get_contact(self, var):
        v = var.strip()
        if not v: return False
        if v in self.timers: return self.timers[v].get("Q", False)
        if v in self.counters: return self.counters[v].get("Q", False)
        if v.upper().startswith("X"): return self.inputs.get(v, False)
        if v.upper().startswith("Y"): return self.outputs.get(v, False)
        return self.bits.get(v, False)
    def _set_bit(self, var, val):
        v = var.strip()
        if v: (self.outputs if v.upper().startswith("Y") else self.bits)[v] = val
    def hmi_get_value(self, var): return self._eval_operand(var)
    def hmi_press_key(self, key, project):
        pages = project.hmi.pages
        if not pages: return
        self.hmi_page = max(0, min(self.hmi_page, len(pages)-1))
        inters = [w for w in pages[self.hmi_page].widgets if w.wtype in ("NUM_EDIT","BTN")]
        if key=="BACK":
            if self.hmi_editing: self.hmi_editing = False
            elif self.hmi_page!=0: self.hmi_page, self.hmi_cursor, self.hmi_editing = 0, 0, False
            return
        if not inters: return
        self.hmi_cursor %= len(inters)
        if not self.hmi_editing:
            if key=="UP": self.hmi_cursor = (self.hmi_cursor-1)%len(inters); return
            if key=="DOWN": self.hmi_cursor = (self.hmi_cursor+1)%len(inters); return
        w = inters[self.hmi_cursor]
        if w.wtype=="NUM_EDIT" and w.var.strip():
            v = w.var.strip(); cur = self.regs.get(v, 0)
            if key=="OK": self.hmi_editing = not self.hmi_editing
            elif self.hmi_editing and key=="UP": self.regs[v] = min(w.max_val, cur+w.step)
            elif self.hmi_editing and key=="DOWN": self.regs[v] = max(w.min_val, cur-w.step)
        elif w.wtype=="BTN" and key=="OK":
            if w.action=="GOTO_PAGE": self.hmi_page, self.hmi_cursor, self.hmi_editing = max(0,min(len(pages)-1,w.target_page)), 0, False
            elif w.var.strip():
                v = w.var.strip()
                if w.action=="PULSE": self._set_bit(v, True); self.hmi_pulse_queue.add(v)
                else: self._set_bit(v, not self._get_contact(v))
    def _merge_bool_nodes(self, rung, col_k, raw):
        parent = list(range(rung.rows))
        def find(i):
            while parent[i]!=i: parent[i]=parent[parent[i]]; i=parent[i]
            return i
        for r in range(rung.rows-1):
            if rung.v_wires[r][col_k]:
                ri, rj = find(r), find(r+1)
                if ri!=rj: parent[rj]=ri
        groups: Dict[int, List[int]] = {}
        for r in range(rung.rows): groups.setdefault(find(r),[]).append(r)
        merged = [False]*rung.rows
        for rg in groups.values():
            val = any(raw[r] for r in rg)
            for r in rg: merged[r] = val
        return merged
    def step(self, project):
        now = time.monotonic(); self.node_power.clear(); self.cell_active.clear()
        ai, aai, ao = collect_all_io(project)
        for x in ai: self.inputs.setdefault(x, False)
        for a in aai: self.analogs.setdefault(a, 0)
        for y in ao: self.outputs.setdefault(y, False)
        for r_idx, rung in enumerate(project.rungs):
            np = self._merge_bool_nodes(rung, 0, [True]+[False]*(rung.rows-1))
            for r in range(rung.rows): self.node_power[(r_idx,r,0)] = np[r]
            for c in range(rung.cols):
                raw = [False]*rung.rows
                for r in range(rung.rows):
                    cell = rung.cells[r][c]; ip, et, var, op = np[r], cell.elem_type, cell.var.strip(), False
                    if et=="WIRE": op = ip
                    elif et=="NO": op = ip and self._get_contact(var)
                    elif et=="NC": op = ip and not self._get_contact(var)
                    elif et=="R_TRIG": k=("RT",r_idx,r,c); prev=self.edges.get(k,False); self.edges[k]=ip; op=ip and not prev
                    elif et=="F_TRIG": k=("FT",r_idx,r,c); prev=self.edges.get(k,False); self.edges[k]=ip; op=(not ip) and prev
                    elif et=="CMP" and var: lv, rv = self._eval_operand(var), self._eval_operand(cell.src1); op = ip and {"==":lv==rv,"!=":lv!=rv,">":lv>rv,">=":lv>=rv,"<":lv<rv,"<=":lv<=rv}.get(cell.op or "==",False)
                    elif et=="TON" and var:
                        ts = self.timers.setdefault(var,{"type":"TON","start":now,"prev":False,"Q":False,"et":0}); pt = max(1,int(cell.param))
                        if ip:
                            if not ts["prev"]: ts["start"]=now
                            em=int((now-ts["start"])*1000); ts["et"]=min(em,pt)
                            if em>=pt: ts["Q"]=True
                        else: ts["Q"], ts["et"] = False, 0
                        ts["prev"]=ip; op=ts["Q"]
                    elif et=="TOF" and var:
                        ts = self.timers.setdefault(var,{"type":"TOF","start":now,"prev":False,"Q":False,"et":0}); pt = max(1,int(cell.param))
                        if ip: ts["Q"], ts["et"] = True, 0
                        else:
                            if ts["prev"]: ts["start"]=now
                            if ts["Q"]:
                                em=int((now-ts["start"])*1000); ts["et"]=min(em,pt)
                                if em>=pt: ts["Q"]=False
                            else: ts["et"]=0
                        ts["prev"]=ip; op=ts["Q"]
                    elif et=="CTU" and var:
                        pv=max(1,int(cell.param)); cs=self.counters.setdefault(var,{"cv":0,"pv":pv,"prev":False,"Q":False}); cs["pv"]=pv
                        if ip and not cs["prev"]: cs["cv"]+=1
                        cs["prev"]=ip; cs["Q"]=(cs["cv"]>=pv); op=cs["Q"]
                    elif et=="SCALE" and var:
                        if ip:
                            sv=self._eval_operand(cell.src1); imn,imx,omn,omx=_parse_scale(cell.src2)
                            sv=max(min(imn,imx),min(max(imn,imx),sv)); self.regs[var]=omn+int((sv-imn)*(omx-omn)/((imx-imn) or 1))
                        op=ip
                    elif et=="MATH" and var:
                        k=("M",r_idx,r,c); pe=self.edges.get(k,False); self.edges[k]=ip
                        if (ip and not pe) if cell.pulse_edge else ip:
                            v1,v2,mop=self._eval_operand(cell.src1),self._eval_operand(cell.src2),cell.op or "MOV"
                            self.regs[var]={"MOV":v1,"ADD":v1+v2,"SUB":v1-v2,"MUL":v1*v2,"DIV":(v1//v2) if v2!=0 else 0}.get(mop,v1)
                        op=ip
                    elif et=="PWM" and var: self.pwm[var]=max(0,min(255,self._eval_operand(cell.src1))) if ip else 0; op=ip
                    elif et in ("PLSY","PLSR") and var:
                        pk=(r_idx,r,c); freq=max(0,self._eval_operand(cell.src1)); tgt=abs(self._eval_operand(cell.src2))
                        st=self.plsy.setdefault(pk,{"pin":var,"mode":et,"active":False,"done":False,"sent":0,"target":tgt,"freq":freq,"cur_f":0,"start_t":now,"last_t":now})
                        st["pin"],st["mode"],st["freq"],st["target"]=var,et,freq,tgt
                        if not ip: st["active"],st["done"],st["sent"],st["cur_f"],st["last_t"]=False,False,0,0,now
                        elif not st["active"]: st["active"],st["done"],st["sent"],st["start_t"],st["last_t"]=True,False,0,now,now
                        elif not st["done"] and freq>0:
                            cf=freq
                            if et=="PLSR" and cell.param>0:
                                el,mf=(now-st["start_t"])*1000,max(50,freq//8)
                                if el<cell.param: cf=int(mf+(freq-mf)*el/cell.param)
                                if tgt>0: dp,rem=max(10,int(freq*(cell.param/2000.0))),tgt-st["sent"]; cf=min(cf,int(mf+(freq-mf)*rem/dp)) if rem<dp else cf
                            st["cur_f"]=cf; delta=int((now-st["last_t"])*max(1,cf))
                            if delta>0:
                                st["last_t"]+=delta/max(1,cf); st["sent"]+=delta
                                if tgt>0 and st["sent"]>=tgt: st["sent"],st["done"]=tgt,True
                        else: st["cur_f"]=0
                        op=st["done"]
                    elif et=="COIL" and var: self._set_bit(var,ip); op=ip
                    elif et=="SET" and var:
                        if ip: self._set_bit(var,True)
                        op=ip
                    elif et=="ALT" and var:
                        k=("ALT",r_idx,r,c); pe=self.edges.get(k,False); self.edges[k]=ip
                        if ip and not pe: self._set_bit(var, not self._get_contact(var))
                        op=ip
                    elif et=="RESET" and var:
                        if ip:
                            if var in self.counters: self.counters[var]["cv"],self.counters[var]["Q"]=0,False
                            elif var in self.timers: self.timers[var]["Q"],self.timers[var]["et"]=False,0
                            else: self._set_bit(var,False)
                        op=ip
                    raw[r]=op; self.cell_active[(r_idx,r,c)]=op if et in ("NO","NC","R_TRIG","F_TRIG","CMP","TON","TOF","CTU","PLSY","PLSR","WIRE") else ip
                np = self._merge_bool_nodes(rung, c+1, raw)
                for r in range(rung.rows): self.node_power[(r_idx,r,c+1)] = np[r]
        if self.hmi_pulse_queue:
            for pv in list(self.hmi_pulse_queue): self._set_bit(pv, False)
            self.hmi_pulse_queue.clear()

def is_arduino_cli_installed():
    return shutil.which("arduino-cli") is not None

def find_arduino_ide_avrdude():
    candidates = [
        r"C:\Program Files (x86)\Arduino\hardware\tools\avr\bin\avrdude.exe",
        r"C:\Program Files\Arduino\hardware\tools\avr\bin\avrdude.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Arduino15\packages\arduino\tools\avrdude"),
        os.path.expandvars(r"%USERPROFILE%\AppData\Local\Arduino15\packages\arduino\tools\avrdude"),
    ]
    for p in candidates:
        if os.path.isfile(p) and os.path.basename(p).lower().startswith("avrdude"):
            return p
        if os.path.isdir(p):
            for rt, _, fs in os.walk(p):
                for name in ("avrdude.exe", "avrdude"):
                    if name in fs:
                        return os.path.join(rt, name)
    return shutil.which("avrdude") or shutil.which("avrdude.exe") or ""

def scan_com_ports():
    ports = []
    if not is_arduino_cli_installed():
        return ports, "Khong tim thay 'arduino-cli'."
    try:
        kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
        res = subprocess.run(
            ["arduino-cli", "board", "list"],
            capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=15, **kw,
        )
        txt = _strip_ansi((res.stdout + "\n" + res.stderr).strip())
        for m in re.finditer(r"\b(COM\d+|/dev/tty\S+)", txt):
            if m.group(1) not in ports:
                ports.append(m.group(1))
        return ports, txt
    except Exception as e:
        return ports, f"Loi quet: {e}"

def _find_hex_file(hdir: str) -> str:
    candidates = []
    try:
        for name in os.listdir(hdir):
            low = name.lower()
            if low.endswith(".hex"):
                full = os.path.join(hdir, name)
                candidates.append((1 if "with_bootloader" in low else 0, full))
    except OSError:
        return ""
    if not candidates:
        return ""
    candidates.sort(key=lambda x: (x[0], len(x[1])))
    return candidates[0][1]

def _find_avrdude_conf(avrdude_bin: str) -> str:
    if not avrdude_bin:
        return ""
    base = os.path.dirname(os.path.abspath(avrdude_bin))
    for c in (
        os.path.join(base, "..", "etc", "avrdude.conf"),
        os.path.join(base, "avrdude.conf"),
        os.path.join(base, "..", "avrdude.conf"),
        os.path.join(base, "..", "..", "etc", "avrdude.conf"),
    ):
        conf = os.path.abspath(c)
        if os.path.isfile(conf):
            return conf
    cur = base
    for _ in range(4):
        cur = os.path.dirname(cur)
        for trial in (os.path.join(cur, "etc", "avrdude.conf"), os.path.join(cur, "avrdude.conf")):
            if os.path.isfile(trial):
                return trial
    return ""

def compile_and_upload(cpp_code: str, cfg: PinConfig, do_upload: bool):
    if not is_arduino_cli_installed():
        return False, (
            "[LOI] Khong tim thay 'arduino-cli' trong PATH.\n"
            "Hay cai arduino-cli, them vao PATH, roi: arduino-cli core install arduino:avr"
        )
    if not (cfg.fqbn or "").strip():
        return False, "[LOI] FQBN trong. Hay chon MCU trong cua so I/O & Nap."
    logs, tmp = [], tempfile.mkdtemp(prefix="ladder_plc_")
    sdir, hdir = os.path.join(tmp, "plc_sketch"), os.path.join(tmp, "hex")
    os.makedirs(sdir, exist_ok=True)
    os.makedirs(hdir, exist_ok=True)
    kw = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
    try:
        sketch_path = os.path.join(sdir, "plc_sketch.ino")
        with open(sketch_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(cpp_code)
        logs.append(f"[1/2] Dang bien dich FQBN = {cfg.fqbn} ...")
        logs.append(f"    Sketch: {sketch_path}")
        # Uu tien thu vien dong goi cung PLC Studio (thu muc libraries can nam canh file .py/.exe).
        local_libraries = _arduino_library_dir()
        compile_cmd = ["arduino-cli", "compile", "--fqbn", cfg.fqbn, "--output-dir", hdir]
        if os.path.isdir(local_libraries):
            compile_cmd += ["--libraries", local_libraries]
            logs.append(f"    Thu vien cuc bo: {local_libraries}")
        compile_cmd.append(sdir)
        cp = subprocess.run(
            compile_cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=180, **kw,
        )
        for s in (cp.stdout, cp.stderr):
            if s:
                logs.append(_strip_ansi(s.strip()))
        if cp.returncode != 0:
            return False, "\n".join(logs + [
                "[THAT BAI] Bien dich co loi. Kiem tra FQBN / core (arduino-cli core install ...)."
            ])
        logs.append("[OK] Bien dich thanh cong!")
        try:
            built = sorted(os.listdir(hdir))
            logs.append("    Artifacts: " + (", ".join(built) if built else "(trong)"))
        except OSError:
            built = []
        if not do_upload:
            return True, "\n".join(logs)

        port = (cfg.port or "").strip()
        if not port:
            return False, "\n".join(logs + [
                "[LOI] Chua chon cong COM. Hay quet board va chon port."
            ])
        # Quan trong: KHONG mo pyserial truoc khi nap.
        # Mo/dong tay de gay "can't set com-state" / error 31 tren CH340,
        # trong khi Arduino IDE van nap binh thuong.
        time.sleep(0.5)

        hf = _find_hex_file(hdir)
        if not hf:
            for name in ("plc_sketch.ino.hex", "plc_sketch.hex"):
                trial = os.path.join(hdir, name)
                if os.path.isfile(trial):
                    hf = trial
                    break
        if hf:
            logs.append(f"    HEX: {os.path.basename(hf)}")
        else:
            logs.append("    [CANH BAO] Khong tim thay file .hex.")

        ct = (cfg.avrdude_path or "").strip()
        if not ct or not os.path.isfile(ct):
            auto = find_arduino_ide_avrdude()
            if auto:
                ct = auto
                logs.append(f"    Tu dong dung avrdude Arduino IDE: {ct}")

        is_avrdude = False
        if ct and os.path.isfile(ct):
            bn = os.path.basename(ct).lower()
            is_avrdude = bn in ("avrdude.exe", "avrdude") or bn.startswith("avrdude")

        prof = MCU_PROFILES.get(cfg.mcu_name, MCU_PROFILES["Arduino Uno R3 (ATmega328P)"])
        mcu = (prof.get("avrdude_mcu") or "").strip()
        use_custom = bool(is_avrdude and hf and mcu)

        if use_custom:
            prog = prof.get("avrdude_prog") or "arduino"
            baud = cfg.upload_baud if cfg.upload_baud in ("115200", "57600", "19200", "9600") else (prof.get("baud") or "115200")
            conf = _find_avrdude_conf(ct)
            cmd = [ct]
            if conf:
                cmd += ["-C", conf]
                logs.append(f"    avrdude.conf: {conf}")
            else:
                logs.append("    [CANH BAO] Khong tim thay avrdude.conf.")
            cmd += [f"-p{mcu}", f"-c{prog}", f"-P{port}", f"-b{baud}", "-D", f"-Uflash:w:{hf}:i"]
            logs.append(f"[2/2] Dang nap bang avrdude (giong IDE) ({port} @ {baud}, {mcu}/{prog}) ...")
            logs.append("    CMD: " + " ".join(cmd))
            up = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120, **kw)
            # retry 1 lan neu loi COM, khong cham serial bang pyserial
            err_l = ((up.stdout or "") + "\n" + (up.stderr or "")).lower()
            if up.returncode != 0 and any(x in err_l for x in ("can't set com-state", "ser_open", "access is denied", "not functioning")):
                logs.append("    Loi COM — cho 2s, nap avrdude 1 lan...")
                time.sleep(2.0)
                up = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120, **kw)
        else:
            logs.append(f"[2/2] Dang nap qua arduino-cli xuong {port} ...")
            cmd = ["arduino-cli", "upload", "-p", port, "--fqbn", cfg.fqbn, "--input-dir", hdir]
            logs.append("    CMD: " + " ".join(cmd))
            up = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120, **kw)
            if up.returncode != 0 and ("unknown flag" in (up.stderr or "").lower() or "input-dir" in (up.stderr or "").lower()):
                logs.append("    Retry: arduino-cli upload (khong --input-dir) ...")
                cmd = ["arduino-cli", "upload", "-p", port, "--fqbn", cfg.fqbn, sdir]
                up = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=180, **kw)
            err_l = ((up.stdout or "") + "\n" + (up.stderr or "")).lower()
            if up.returncode != 0 and any(x in err_l for x in ("can't set com-state", "ser_open", "access is denied", "not functioning")):
                logs.append("    Loi COM — cho 2s, thu arduino-cli 1 lan...")
                time.sleep(2.0)
                up = subprocess.run(cmd, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120, **kw)

        for s in (up.stdout, up.stderr):
            if s:
                logs.append(_strip_ansi(s.strip()))
        if up.returncode != 0:
            err_txt = ((up.stdout or "") + "\n" + (up.stderr or "")).lower()
            hint = [
                "[THAT BAI] Nap code that bai.",
                "Goi y:",
                "  - Dong Serial Monitor / Online / Arduino IDE truoc khi nap.",
                "  - Trong I/O & Nap bam 'Tim' de tro avrdude.exe cua Arduino IDE.",
                "  - Nano bootloader cu: chon 'Arduino Nano (Old Bootloader)'.",
            ]
            if any(x in err_txt for x in ("can't set com-state", "ser_open", "not functioning")):
                hint += [
                    "",
                    ">>> IDE nap duoc ma app khong:",
                    "  1) Dong het Arduino IDE (de nha COM).",
                    "  2) Bam 'Tim' avrdude trong I/O & Nap (dung cung tool voi IDE).",
                    "  3) Thu nạp lai; neu van loi, restart may / rut cam USB.",
                ]
            return False, "\n".join(logs + hint)
        logs.append("[OK] Nap code thanh cong!")
        return True, "\n".join(logs)
    except subprocess.TimeoutExpired:
        return False, "\n".join(logs + ["[LOI] Timeout khi bien dich / nap."])
    except Exception as e:
        return False, "\n".join(logs + [f"[LOI] {e}"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)



# =========================================================
# 3. HOP THOAI CAU HINH PHAN TU
# =========================================================
class MathDialog(tk.Toplevel):
    def __init__(self, p, cell=None):
        super().__init__(p); self.title("Phép tính (MATH)"); self.resizable(False,False); self.result=None
        self.vo,self.vd,self.vs1,self.vs2,self.ve = tk.StringVar(value=cell.op if(cell and cell.op)else"MOV"),tk.StringVar(value=cell.var if(cell and cell.var)else"D0"),tk.StringVar(value=cell.src1 if(cell and cell.src1)else"100"),tk.StringVar(value=cell.src2 if(cell and cell.src2)else"1"),tk.BooleanVar(value=cell.pulse_edge if cell else True)
        f=ttk.Frame(self,padding=14); f.pack(fill=tk.BOTH,expand=True)
        ttk.Label(f,text="Phép toán:").grid(row=0,column=0,sticky="w",pady=4); cb=ttk.Combobox(f,textvariable=self.vo,values=("MOV","ADD","SUB","MUL","DIV"),state="readonly",width=18); cb.grid(row=0,column=1,pady=4); cb.bind("<<ComboboxSelected>>",self._t)
        ttk.Label(f,text="Toán hạng 1:").grid(row=1,column=0,sticky="w",pady=4); ttk.Entry(f,textvariable=self.vs1).grid(row=1,column=1,pady=4)
        ttk.Label(f,text="Toán hạng 2:").grid(row=2,column=0,sticky="w",pady=4); self.e2=ttk.Entry(f,textvariable=self.vs2); self.e2.grid(row=2,column=1,pady=4)
        ttk.Label(f,text="Đích:").grid(row=3,column=0,sticky="w",pady=4); ttk.Entry(f,textvariable=self.vd).grid(row=3,column=1,pady=4)
        ttk.Checkbutton(f,text="Cạnh lên (Pulse ↑)",variable=self.ve).grid(row=4,column=0,columnspan=2,sticky="w",pady=5)
        bf=ttk.Frame(f); bf.grid(row=5,column=0,columnspan=2,pady=6); ttk.Button(bf,text="OK",command=self._ok).pack(side=tk.LEFT,padx=5); ttk.Button(bf,text="Hủy",command=self.destroy).pack(side=tk.LEFT,padx=5)
        self._t(); self.transient(p); self.grab_set(); self.wait_window(self)
    def _t(self,_=None): self.e2.configure(state="disabled" if self.vo.get()=="MOV" else "normal")
    def _ok(self):
        if self.vd.get().strip(): self.result=Cell("MATH",self.vd.get().strip(),op=self.vo.get(),src1=self.vs1.get().strip()or"0",src2=self.vs2.get().strip()or"0",pulse_edge=self.ve.get()); self.destroy()

class ScaleDialog(tk.Toplevel):
    def __init__(self, p, cell=None):
        super().__init__(p); self.title("Quy đổi Analog (SCALE)"); self.resizable(False,False); self.result=None
        imn,imx,omn,omx=_parse_scale(cell.src2 if cell else "0,1023,0,5000")
        self.vs,self.vd,self.vi1,self.vi2,self.vo1,self.vo2 = tk.StringVar(value=cell.src1 if(cell and cell.src1)else"AI0"),tk.StringVar(value=cell.var if(cell and cell.var)else"D0"),tk.IntVar(value=imn),tk.IntVar(value=imx),tk.IntVar(value=omn),tk.IntVar(value=omx)
        f=ttk.Frame(self,padding=14); f.pack(fill=tk.BOTH,expand=True)
        for i,(l,v) in enumerate([("Ngõ vào (AI0,D*):",self.vs),("In Min:",self.vi1),("In Max:",self.vi2),("Out Min:",self.vo1),("Out Max:",self.vo2),("Đích (D*):",self.vd)]):
            ttk.Label(f,text=l).grid(row=i,column=0,sticky="w",pady=3); ttk.Entry(f,textvariable=v,width=16).grid(row=i,column=1,pady=3)
        bf=ttk.Frame(f); bf.grid(row=6,column=0,columnspan=2,pady=8); ttk.Button(bf,text="OK",command=self._ok).pack(side=tk.LEFT,padx=5); ttk.Button(bf,text="Hủy",command=self.destroy).pack(side=tk.LEFT,padx=5)
        self.transient(p); self.grab_set(); self.wait_window(self)
    def _ok(self):
        if self.vd.get().strip() and self.vs.get().strip(): self.result=Cell("SCALE",self.vd.get().strip(),src1=self.vs.get().strip(),src2=f"{self.vi1.get()},{self.vi2.get()},{self.vo1.get()},{self.vo2.get()}"); self.destroy()

class CmpDialog(tk.Toplevel):
    def __init__(self, p, cell=None):
        super().__init__(p); self.title("So sánh (CMP)"); self.resizable(False,False); self.result=None
        self.vl,self.vo,self.vr=tk.StringVar(value=cell.var if(cell and cell.var)else"AI0"),tk.StringVar(value=cell.op if(cell and cell.op)else">="),tk.StringVar(value=cell.src1 if(cell and cell.src1)else"500")
        f=ttk.Frame(self,padding=14); f.pack(fill=tk.BOTH,expand=True)
        ttk.Label(f,text="Vế trái:").grid(row=0,column=0,sticky="w",pady=4); ttk.Entry(f,textvariable=self.vl).grid(row=0,column=1,pady=4)
        ttk.Label(f,text="So sánh:").grid(row=1,column=0,sticky="w",pady=4); ttk.Combobox(f,textvariable=self.vo,values=("==","!=",">",">=","<","<="),state="readonly",width=10).grid(row=1,column=1,sticky="w",pady=4)
        ttk.Label(f,text="Vế phải:").grid(row=2,column=0,sticky="w",pady=4); ttk.Entry(f,textvariable=self.vr).grid(row=2,column=1,pady=4)
        bf=ttk.Frame(f); bf.grid(row=3,column=0,columnspan=2,pady=8); ttk.Button(bf,text="OK",command=self._ok).pack(side=tk.LEFT,padx=5); ttk.Button(bf,text="Hủy",command=self.destroy).pack(side=tk.LEFT,padx=5)
        self.transient(p); self.grab_set(); self.wait_window(self)
    def _ok(self):
        if self.vl.get().strip(): self.result=Cell("CMP",self.vl.get().strip(),op=self.vo.get(),src1=self.vr.get().strip()or"0"); self.destroy()

class PulseDialog(tk.Toplevel):
    def __init__(self, p, mode="PLSY", cell=None, outs=None):
        super().__init__(p); self.title(f"Phát xung {mode}"); self.resizable(False,False); self.mode,self.result=mode,None; os_=outs or ["Y0","Y1"]
        self.vp,self.vd,self.vf,self.vc,self.va=tk.StringVar(value=cell.var if(cell and cell.var)else os_[0]),tk.StringVar(value=cell.op if cell else ""),tk.StringVar(value=cell.src1 if(cell and cell.src1)else"1000"),tk.StringVar(value=cell.src2 if(cell and cell.src2)else"2000"),tk.IntVar(value=cell.param if cell else 300)
        f=ttk.Frame(self,padding=14); f.pack(fill=tk.BOTH,expand=True)
        ttk.Label(f,text="Chân xung:").grid(row=0,column=0,sticky="w",pady=4); ttk.Combobox(f,textvariable=self.vp,values=os_,width=16).grid(row=0,column=1,pady=4)
        ttk.Label(f,text="Tần số Hz:").grid(row=1,column=0,sticky="w",pady=4); ttk.Entry(f,textvariable=self.vf).grid(row=1,column=1,pady=4)
        ttk.Label(f,text="Số xung (0=∞):").grid(row=2,column=0,sticky="w",pady=4); ttk.Entry(f,textvariable=self.vc).grid(row=2,column=1,pady=4)
        if mode=="PLSR":
            ttk.Label(f,text="Chân DIR:").grid(row=3,column=0,sticky="w",pady=4); ttk.Combobox(f,textvariable=self.vd,values=[""]+os_,width=16).grid(row=3,column=1,pady=4)
            ttk.Label(f,text="Tăng/Giảm tốc(ms):").grid(row=4,column=0,sticky="w",pady=4); ttk.Entry(f,textvariable=self.va).grid(row=4,column=1,pady=4)
        bf=ttk.Frame(f); bf.grid(row=5,column=0,columnspan=2,pady=8); ttk.Button(bf,text="OK",command=self._ok).pack(side=tk.LEFT,padx=5); ttk.Button(bf,text="Hủy",command=self.destroy).pack(side=tk.LEFT,padx=5)
        self.transient(p); self.grab_set(); self.wait_window(self)
    def _ok(self):
        if self.vp.get().strip(): self.result=Cell(self.mode,self.vp.get().strip(),max(0,int(self.va.get()))if self.mode=="PLSR"else 0,self.vd.get().strip()if self.mode=="PLSR"else"",self.vf.get().strip()or"1000",self.vc.get().strip()or"0"); self.destroy()

class PwmDialog(tk.Toplevel):
    def __init__(self, p, cell=None, outs=None):
        super().__init__(p); self.title("PWM (0..255)"); self.resizable(False,False); self.result=None; os_=outs or ["Y0","Y1"]
        self.vp,self.vd=tk.StringVar(value=cell.var if(cell and cell.var)else os_[0]),tk.StringVar(value=cell.src1 if(cell and cell.src1)else"128")
        f=ttk.Frame(self,padding=14); f.pack(fill=tk.BOTH,expand=True)
        ttk.Label(f,text="Chân PWM:").grid(row=0,column=0,sticky="w",pady=4); ttk.Combobox(f,textvariable=self.vp,values=os_,width=16).grid(row=0,column=1,pady=4)
        ttk.Label(f,text="Duty 0..255:").grid(row=1,column=0,sticky="w",pady=4); ttk.Entry(f,textvariable=self.vd).grid(row=1,column=1,pady=4)
        bf=ttk.Frame(f); bf.grid(row=2,column=0,columnspan=2,pady=8); ttk.Button(bf,text="OK",command=self._ok).pack(side=tk.LEFT,padx=5); ttk.Button(bf,text="Hủy",command=self.destroy).pack(side=tk.LEFT,padx=5)
        self.transient(p); self.grab_set(); self.wait_window(self)
    def _ok(self):
        if self.vp.get().strip(): self.result=Cell("PWM",self.vp.get().strip(),src1=self.vd.get().strip()or"128"); self.destroy()

class HmiWidgetDialog(tk.Toplevel):
    def __init__(self, p, widget=None, page_count=1):
        super().__init__(p); self.title("Thiết kế phần tử HMI TFT"); self.resizable(False,False); self.result=None
        w = widget or HmiWidget("BTN",12,100,w=130,h=28,text="NUT BAM",var="M0")
        self.vt,self.vx,self.vy,self.vw,self.vh=tk.StringVar(value=w.wtype),tk.IntVar(value=w.x),tk.IntVar(value=w.y),tk.IntVar(value=w.w),tk.IntVar(value=w.h)
        self.vtx,self.voff,self.vv,self.vact=tk.StringVar(value=w.text),tk.StringVar(value=w.text_off),tk.StringVar(value=w.var),tk.StringVar(value=w.action or"TOGGLE")
        self.vtp,self.vst,self.vmin,self.vmax=tk.IntVar(value=w.target_page+1),tk.IntVar(value=w.step),tk.IntVar(value=w.min_val),tk.IntVar(value=w.max_val)
        self.vun,self.vfg,self.vbg,self.vfs,self.vb,self.vi=tk.StringVar(value=w.unit),tk.StringVar(value=w.fg_color),tk.StringVar(value=w.bg_color),tk.IntVar(value=w.font_size),tk.BooleanVar(value=w.bold),tk.BooleanVar(value=w.italic)
        self.valign,self.vic=tk.StringVar(value=w.align if w.align in("LEFT","CENTER","RIGHT")else"LEFT"),tk.StringVar(value=w.icon if w.icon in HMI_ICONS else"NONE")
        f=ttk.Frame(self,padding=14); f.pack(fill=tk.BOTH,expand=True)
        for i,(l,wd) in enumerate([("Loại:",ttk.Combobox(f,textvariable=self.vt,values=HMI_WIDGET_TYPES,state="readonly",width=15)),("Nhãn/ON:",ttk.Entry(f,textvariable=self.vtx,width=17)),("Chữ OFF:",ttk.Entry(f,textvariable=self.voff,width=17)),
                                    ("Biến PLC:",ttk.Entry(f,textvariable=self.vv,width=17)),("Icon:",ttk.Combobox(f,textvariable=self.vic,values=HMI_ICONS,state="readonly",width=15)),
                                    ("Hành động:",ttk.Combobox(f,textvariable=self.vact,values=("TOGGLE","PULSE","GOTO_PAGE"),state="readonly",width=15)),(f"Trang(1..{max(1,page_count)}):",ttk.Entry(f,textvariable=self.vtp,width=17)),("Đơn vị:",ttk.Entry(f,textvariable=self.vun,width=17))]):
            ttk.Label(f,text=l).grid(row=i,column=0,sticky="w",pady=3,padx=(0,6)); wd.grid(row=i,column=1,sticky="ew",pady=3,padx=(0,12))
        for i,(l,wd) in enumerate([("X:",ttk.Entry(f,textvariable=self.vx,width=12)),("Y:",ttk.Entry(f,textvariable=self.vy,width=12)),("Rộng W:",ttk.Entry(f,textvariable=self.vw,width=12)),("Cao H:",ttk.Entry(f,textvariable=self.vh,width=12)),
                                    ("Step:",ttk.Entry(f,textvariable=self.vst,width=12)),("Min:",ttk.Entry(f,textvariable=self.vmin,width=12)),("Max:",ttk.Entry(f,textvariable=self.vmax,width=12))]):
            ttk.Label(f,text=l).grid(row=i,column=2,sticky="w",pady=3,padx=(0,6)); wd.grid(row=i,column=3,sticky="ew",pady=3)
        ttk.Label(f,text="Cỡ/Lề:").grid(row=7,column=2,sticky="w",pady=3); rf=ttk.Frame(f); rf.grid(row=7,column=3,sticky="ew",pady=3)
        ttk.Combobox(rf,textvariable=self.vfs,values=(1,2,3),state="readonly",width=3).pack(side=tk.LEFT,padx=(0,3)); ttk.Combobox(rf,textvariable=self.valign,values=("LEFT","CENTER","RIGHT"),state="readonly",width=7).pack(side=tk.LEFT)
        sf=ttk.Frame(f); sf.grid(row=8,column=0,columnspan=4,sticky="ew",pady=6)
        ttk.Checkbutton(sf,text="Đậm",variable=self.vb).pack(side=tk.LEFT,padx=(0,8)); ttk.Checkbutton(sf,text="Nghiêng",variable=self.vi).pack(side=tk.LEFT,padx=(0,10))
        self.bfg=tk.Button(sf,text=" Màu chữ/ON ",bg=self.vfg.get(),fg="#000"if self.vfg.get().lower()>"#888888"else"#fff",command=lambda:self._pick(self.vfg,self.bfg)); self.bfg.pack(side=tk.LEFT,padx=3)
        self.bbg=tk.Button(sf,text=" Màu nền/OFF ",bg=self.vbg.get(),fg="#000"if self.vbg.get().lower()>"#888888"else"#fff",command=lambda:self._pick(self.vbg,self.bbg)); self.bbg.pack(side=tk.LEFT,padx=3)
        bf=ttk.Frame(f); bf.grid(row=9,column=0,columnspan=4,pady=8); ttk.Button(bf,text="OK",command=self._ok).pack(side=tk.LEFT,padx=5); ttk.Button(bf,text="Hủy",command=self.destroy).pack(side=tk.LEFT,padx=5)
        self.transient(p); self.grab_set(); self.wait_window(self)
    def _pick(self, v, b):
        _, hc = colorchooser.askcolor(color=v.get(), parent=self)
        if hc: v.set(hc); b.configure(bg=hc, fg="#000"if hc.lower()>"#888888"else"#fff")
    def _ok(self):
        try:
            self.result=HmiWidget(self.vt.get(),int(self.vx.get()),int(self.vy.get()),max(16,int(self.vw.get())),max(12,int(self.vh.get())),self.vtx.get().strip(),self.voff.get().strip()or"OFF",self.vv.get().strip(),self.vact.get(),max(0,int(self.vtp.get())-1),max(1,int(self.vst.get())),int(self.vmin.get()),int(self.vmax.get()),self.vun.get().strip(),self.vfg.get(),self.vbg.get(),int(self.vfs.get()),self.vb.get(),self.vi.get(),self.valign.get(),self.vic.get()); self.destroy()
        except Exception as e: messagebox.showerror("Lỗi",str(e),parent=self)


# =========================================================
# 4. UNG DUNG CHINH (CUA SO DOC LAP MO TU THANH CONG CU)
# =========================================================
BASE_W, BASE_H, RAIL_X, TOP_PAD = 100, 64, 36, 18

class LadderIDEApp:
    def __init__(self, root: tk.Tk):
        self.root = root; self.root.geometry("1260x800"); self.root.minsize(980, 650)
        self._apply_app_logo(); self._setup_styles()
        self.project, self.current_file, self.is_dirty, self.zoom = PLCProject.create_default(), None, False, 1.0
        self._load_local_settings()
        self.undo_stack, self.redo_stack, self.clipboard_cells = [], [], []
        self.selected_cells, self.selected_vwires, self.drag_start, self.is_dragging = set(), set(), None, False
        self.hmi_design_page, self.hmi_selected_idx, self.hmi_drag_mode, self.hmi_drag_offset, self.hmi_scale = 0, None, None, None, 1.0
        self.hmi_grid_enabled = True
        self.simulator = LadderSimulator()
        self.sim_running, self.sim_after_id, self.online_running, self.online_ser, self.online_after_id = False, None, False, None, None
        self.sim_in_buttons, self.sim_ai_vars, self.sim_ai_val_labels, self.sim_led_items = {}, {}, {}, {}
        self.active_tool, self.tool_buttons, self.quick_var, self.rung_bounds = tk.StringVar(value="NO"), {}, tk.StringVar(value="X0"), []

        # Cac cua so chuc nang doc lap (Toplevel Singleton)
        self.win_hmi = self.win_sim = self.win_cpp = self.win_io = self.win_log = self.win_wiring = self.win_help = self.win_libraries = None

        self._build_menu(); self._build_main_ui(); self._bind_shortcuts()
        self._select_tool("NO"); self.refresh_all(mark_dirty=False)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _alive(self, win) -> bool:
        try: return win is not None and bool(win.winfo_exists())
        except tk.TclError: return False

    def _apply_app_logo(self):
        try:
            rgba = render_logo_rgba(32); self.app_icon = tk.PhotoImage(width=32, height=32)
            self.app_icon.put(" ".join("{"+" ".join(f"#{r:02x}{g:02x}{b:02x}" if a>0 else "#0f172a" for r,g,b,a in rgba[y])+"}" for y in range(32)))
            self.root.iconphoto(True, self.app_icon)
        except Exception: self.app_icon = None

    def _load_local_settings(self):
        if os.path.isfile(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE,"r",encoding="utf-8") as f: d = json.load(f)
                self.project.config.port = d.get("port", self.project.config.port)
                self.project.config.avrdude_path = d.get("avrdude_path", "")
                self.project.config.upload_baud = d.get("upload_baud", "Auto")
            except Exception: pass

    def _save_local_settings(self):
        try:
            with open(SETTINGS_FILE,"w",encoding="utf-8") as f:
                json.dump({"port":self.project.config.port,"avrdude_path":self.project.config.avrdude_path,"upload_baud":self.project.config.upload_baud}, f)
        except Exception: pass

    def _cw(self): return int(BASE_W * self.zoom)
    def _ch(self): return int(BASE_H * self.zoom)

    def _setup_styles(self):
        s = ttk.Style(self.root)
        try: s.theme_use("clam")
        except tk.TclError: pass
        self.root.configure(bg=THEME["sidebar_bg"])
        s.configure(".",font=("Segoe UI",9),background=THEME["sidebar_bg"],foreground=THEME["text_main"])
        s.configure("TFrame",background=THEME["sidebar_bg"])
        s.configure("TLabelframe",background=THEME["panel_bg"],bordercolor=THEME["border"],relief="solid",padding=6)
        s.configure("TLabelframe.Label",font=("Segoe UI",9,"bold"),background=THEME["panel_bg"],foreground=THEME["text_main"])
        s.configure("TLabel",background=THEME["sidebar_bg"],foreground=THEME["text_main"])
        s.configure("TButton",font=("Segoe UI",9,"bold"),padding=(9,5),background="#f8fafc",foreground=THEME["text_main"],bordercolor=THEME["border"],relief="flat")
        s.map("TButton",background=[("pressed",THEME["accent_dark"]),("active","#e1eaf0")],foreground=[("pressed","#ffffff"),("active",THEME["text_main"])])
        s.configure("Primary.TButton",background=THEME["accent"],foreground="#ffffff",bordercolor=THEME["accent"],padding=(10,5))
        s.map("Primary.TButton",background=[("pressed",THEME["accent_dark"]),("active",THEME["accent_dark"])],foreground=[("active","#ffffff")])
        s.configure("Run.TButton",background=THEME["emerald_dark"],foreground="#ffffff",bordercolor=THEME["emerald_dark"],padding=(10,5))
        s.map("Run.TButton",background=[("pressed","#1c624a"),("active","#206e52")],foreground=[("active","#ffffff")])
        s.configure("TEntry",fieldbackground="#ffffff",foreground=THEME["text_main"],bordercolor=THEME["border"],padding=4)
        s.configure("TCombobox",fieldbackground="#ffffff",foreground=THEME["text_main"],bordercolor=THEME["border"],padding=3)
        s.map("TCombobox",fieldbackground=[("readonly","#ffffff")],selectbackground=[("readonly",THEME["accent"])])
        s.configure("Treeview",rowheight=27,font=("Segoe UI",9),fieldbackground="#ffffff",background="#ffffff",foreground=THEME["text_main"],bordercolor=THEME["border"])
        s.map("Treeview",background=[("selected",THEME["accent"])],foreground=[("selected","#ffffff")])
        s.configure("Treeview.Heading",font=("Segoe UI",9,"bold"),background="#e2e8ee",foreground=THEME["text_main"],padding=6,relief="flat")
        s.configure("TSeparator",background=THEME["border"])

    def _build_menu(self):
        mb = tk.Menu(self.root); fm = tk.Menu(mb, tearoff=0)
        fm.add_command(label="Tạo mới (Ctrl+N)", command=self.new_project); fm.add_command(label="Mở file (Ctrl+O)", command=self.load_project)
        fm.add_command(label="Lưu (Ctrl+S)", command=self.save_project); fm.add_command(label="Lưu thành...", command=self.save_project_as)
        fm.add_separator(); fm.add_command(label="Xuất .ino/.cpp", command=self.export_cpp); fm.add_command(label="🎨 Xuất Logo (.ico)", command=self.export_app_logo_ico)
        fm.add_separator(); fm.add_command(label="Thoát", command=self._on_close); mb.add_cascade(label="Tệp", menu=fm)

        em = tk.Menu(mb, tearoff=0)
        em.add_command(label="Hoàn tác (Ctrl+Z)", command=self.undo); em.add_command(label="Làm lại (Ctrl+Y)", command=self.redo)
        em.add_separator(); em.add_command(label="Sao chép (Ctrl+C)", command=self.copy_selected); em.add_command(label="Dán (Ctrl+V)", command=self.paste_selected)
        em.add_command(label="Nối dây tới cuối (W)", command=self.auto_wire_to_end); em.add_command(label="Chọn tất cả (Ctrl+A)", command=self.select_all)
        em.add_command(label="Xóa chọn (Del)", command=self.delete_selected)
        em.add_separator(); em.add_command(label="Chèn Rung", command=self.insert_rung); em.add_command(label="Xóa Rung", command=self.delete_current_rung)
        em.add_command(label="Đẩy Rung lên", command=lambda: self.move_rung(-1)); em.add_command(label="Đẩy Rung xuống", command=lambda: self.move_rung(1))
        em.add_command(label="+ Hàng", command=lambda: self.resize_rung(1,0)); em.add_command(label="+ Cột", command=lambda: self.resize_rung(0,1))
        mb.add_cascade(label="Chỉnh sửa", menu=em)

        wm = tk.Menu(mb, tearoff=0)
        wm.add_command(label="🎨 Thiết kế HMI (TFT)", command=self.open_hmi_window)
        wm.add_command(label="▶ Bảng Mô phỏng & Ép biến", command=self.open_sim_window)
        wm.add_command(label="</> Xem Code C++ & Cảnh báo", command=self.open_cpp_window)
        wm.add_command(label="Mở code trong VS Code...", command=self.open_generated_code_in_vscode)
        wm.add_command(label="⚙ Cấu hình I/O, MCU & Trình nạp", command=self.open_io_window)
        wm.add_command(label="📚 Quản lý thư viện Arduino", command=self.open_library_manager)
        wm.add_command(label="📋 Nhật ký Biên dịch (Build Log)", command=self.open_log_window)
        mb.add_cascade(label="Cửa sổ & Công cụ", menu=wm)
        hm=tk.Menu(mb,tearoff=0); hm.add_command(label="Lỗi thường gặp & cách khắc phục",command=self.open_help_window)
        mb.add_cascade(label="Help / Trợ giúp",menu=hm)
        for menu in (mb,fm,em,wm,hm):
            menu.configure(bg=THEME["topbar_bg"],fg="#e7eef4",activebackground=THEME["accent"],activeforeground="#ffffff",relief=tk.FLAT,borderwidth=0,font=("Segoe UI",9))
        self.root.config(menu=mb)

    def _is_txt(self): return isinstance(self.root.focus_get(), (tk.Entry, ttk.Entry, ttk.Combobox, tk.Text, scrolledtext.ScrolledText))

    def _bind_shortcuts(self):
        for k, f in [("<Control-n>",self.new_project),("<Control-N>",self.new_project),("<Control-o>",self.load_project),("<Control-O>",self.load_project),
                     ("<Control-s>",self.save_project),("<Control-S>",self.save_project),("<Control-Shift-S>",self.save_project_as)]:
            self.root.bind(k, lambda e, fn=f: fn())
        for k, f in [("<Control-z>",self.undo),("<Control-Z>",self.undo),("<Control-y>",self.redo),("<Control-Y>",self.redo),
                     ("<Control-a>",self.select_all),("<Control-A>",self.select_all),("<Control-c>",self.copy_selected),("<Control-C>",self.copy_selected),
                     ("<Control-v>",self.paste_selected),("<Control-V>",self.paste_selected),("<Delete>",self.delete_selected),("<BackSpace>",self.delete_selected),
                     ("<w>",self.auto_wire_to_end),("<W>",self.auto_wire_to_end),("<Return>",self.edit_selected_cell),
                     ("1",lambda:self._select_tool("NO")),("2",lambda:self._select_tool("NC")),("3",lambda:self._select_tool("WIRE")),
                     ("4",lambda:self._select_tool("COIL")),("5",lambda:self._select_tool("VWIRE")),("6",lambda:self._select_tool("SELECT"))]:
            self.root.bind(k, lambda e, fn=f: None if self._is_txt() else (fn(), "break")[1])
        for key, dx, dy in [("<Left>",-1,0),("<Right>",1,0),("<Up>",0,-1),("<Down>",0,1)]:
            self.root.bind(key,lambda e,x=dx,y=dy: None if self._is_txt() else (self._navigate_ladder(x,y),"break")[1])
        for key, tool in [("<F1>","NO"),("<F2>","NC"),("<F3>","COIL"),("<F4>","WIRE"),("<F5>","VWIRE"),("<F6>","SELECT"),
                          ("<F7>","EMPTY"),("<F8>","SET"),("<F9>","RESET"),("<F10>","ALT"),("<F11>","TON"),("<F12>","CTU")]:
            self.root.bind(key,lambda e,t=tool: None if self._is_txt() else (self._select_tool(t),"break")[1])
        self.root.bind("<Control-e>",lambda e: None if self._is_txt() else (self.edit_selected_cell(),"break")[1])
        self.root.bind("<Control-E>",lambda e: None if self._is_txt() else (self.edit_selected_cell(),"break")[1])
        self.root.bind("<space>",lambda e: None if self._is_txt() else (self.toggle_selected_contact(),"break")[1])
        self.root.bind("<Control-Shift-n>",lambda e: None if self._is_txt() else (self.insert_rung(),"break")[1])
        self.root.bind("<Control-Shift-N>",lambda e: None if self._is_txt() else (self.insert_rung(),"break")[1])
        self.root.bind("<Escape>", lambda e: (self.clear_selection(), self._select_tool("SELECT")))

    def _btn(self, p, t, c, bg="#334155", bold=False):
        return tk.Button(p,text=t,command=c,bg=bg,fg="#f8fafc",activebackground=THEME["accent_dark"],activeforeground="#ffffff",
                         relief=tk.FLAT,bd=0,padx=9,pady=5,cursor="hand2",font=("Segoe UI",9,"bold") if bold else ("Segoe UI",9))

    def _build_main_ui(self):
        # Industrial header: separate project navigation from ladder editing controls.
        tb=tk.Frame(self.root,bg=THEME["topbar_bg"],padx=10,pady=5); tb.pack(side=tk.TOP,fill=tk.X)
        nav=tk.Frame(tb,bg=THEME["topbar_bg"]); nav.pack(fill=tk.X)
        brand=tk.Frame(nav,bg=THEME["topbar_bg"]); brand.pack(side=tk.LEFT,padx=(0,12))
        if self.app_icon: tk.Label(brand,image=self.app_icon,bg=THEME["topbar_bg"]).pack(side=tk.LEFT,padx=(0,7))
        tk.Label(brand,text="PLC STUDIO",bg=THEME["topbar_bg"],fg="#f1f5f9",font=("Segoe UI",11,"bold")).pack(anchor="w")
        tk.Label(brand,text="INDUSTRIAL CONTROL",bg=THEME["topbar_bg"],fg="#91a2b2",font=("Segoe UI",7,"bold")).pack(anchor="w")
        tk.Frame(nav,bg="#354454",width=1).pack(side=tk.LEFT,fill=tk.Y,padx=5,pady=3)
        for t,c in [("Tạo mới",self.new_project),("Mở",self.load_project),("Lưu",self.save_project),("Xuất code",self.export_cpp)]: self._btn(nav,t,c,"#263647").pack(side=tk.LEFT,padx=2)
        tk.Frame(nav,bg="#354454",width=1).pack(side=tk.LEFT,fill=tk.Y,padx=7,pady=3)
        self._btn(nav,"Sơ đồ dây",self.open_wiring_window,"#244b55",True).pack(side=tk.LEFT,padx=2)
        self._btn(nav,"HMI Studio",self.open_hmi_window,"#36445c",True).pack(side=tk.LEFT,padx=2)
        self.btn_sim=self._btn(nav,"▶ Mô phỏng",self.toggle_simulation,THEME["emerald_dark"],True); self.btn_sim.pack(side=tk.LEFT,padx=2)
        self.btn_online=self._btn(nav,"● Online",self.toggle_online_monitor,"#23536c",True); self.btn_online.pack(side=tk.LEFT,padx=2)
        self._btn(nav,"C++",self.open_cpp_window,"#263647",True).pack(side=tk.LEFT,padx=2)
        self._btn(nav,"I/O & Nạp",self.open_io_window,"#263647",True).pack(side=tk.LEFT,padx=2)
        self._btn(nav,"Build Log",self.open_log_window,"#263647").pack(side=tk.LEFT,padx=2)

        edit=tk.Frame(tb,bg=THEME["topbar_alt"],padx=6,pady=4); edit.pack(fill=tk.X,pady=(5,0))
        tk.Label(edit,text="LADDER",bg=THEME["topbar_alt"],fg="#93a5b6",font=("Segoe UI",8,"bold")).pack(side=tk.LEFT,padx=(3,6))
        for t,c in [("↶",self.undo),("↷",self.redo),("Xóa",self.delete_selected),("Nối dây",self.auto_wire_to_end),("+ Rung",self.insert_rung),("− Rung",self.delete_current_rung)]: self._btn(edit,t,c,"#334354").pack(side=tk.LEFT,padx=2)
        tk.Frame(edit,bg="#465666",width=1).pack(side=tk.LEFT,fill=tk.Y,padx=7,pady=2)
        tk.Label(edit,text="BIẾN",bg=THEME["topbar_alt"],fg="#9bacba",font=("Segoe UI",8,"bold")).pack(side=tk.LEFT,padx=(1,4))
        tk.Entry(edit,textvariable=self.quick_var,width=8,bg="#111b27",fg="#f1f5f9",insertbackground="#fff",relief=tk.FLAT,font=("Consolas",10,"bold"),justify="center").pack(side=tk.LEFT,ipady=4,padx=2)
        tk.Label(edit,text="F1–F12: phần tử  •  Enter: sửa",bg=THEME["topbar_alt"],fg="#91a2b2",font=("Segoe UI",8)).pack(side=tk.LEFT,padx=9)
        self._btn(edit,"Zoom −",lambda:self._set_zoom(self.zoom-0.15),"#334354").pack(side=tk.RIGHT,padx=2)
        self._btn(edit,"Zoom +",lambda:self._set_zoom(self.zoom+0.15),"#334354").pack(side=tk.RIGHT,padx=2)
        self._btn(edit,"⬆ Nạp",lambda:self.run_build(True),THEME["accent"],True).pack(side=tk.RIGHT,padx=(8,2))
        self._btn(edit,"⚙ Dịch",lambda:self.run_build(False),"#3b4d5e",True).pack(side=tk.RIGHT,padx=2)
        self.var_port=tk.StringVar(value=self.project.config.port)
        tk.Label(edit,text="PORT",bg=THEME["topbar_alt"],fg="#9bacba",font=("Segoe UI",8,"bold")).pack(side=tk.RIGHT,padx=(8,3))
        self.cb_top_port=ttk.Combobox(edit,textvariable=self.var_port,values=["COM3","COM4","COM5","COM6","COM8"],width=8); self.cb_top_port.pack(side=tk.RIGHT,padx=2)
        self._btn(edit,"⟳",self.refresh_com_ports,"#334354").pack(side=tk.RIGHT,padx=2)
        self.cb_top_port.bind("<<ComboboxSelected>>", lambda e: self._on_top_port_change())
        self.cb_top_port.bind("<FocusOut>", lambda e: self._on_top_port_change())

        # Thanh trang thai duoi cung
        sb = tk.Frame(self.root, bg=THEME["sidebar_bg"], height=30, padx=12); sb.pack(side=tk.BOTTOM, fill=tk.X)
        self.lbl_status_left = tk.Label(sb, bg=THEME["sidebar_bg"], fg=THEME["text_main"], font=("Segoe UI",8,"bold")); self.lbl_status_left.pack(side=tk.LEFT, pady=4)
        self.lbl_diag = tk.Label(sb, bg="#dcefe6", fg=THEME["emerald_dark"], font=("Segoe UI",8,"bold"), padx=9,cursor="hand2")
        self.lbl_diag.pack(side=tk.LEFT, padx=12, pady=2); self.lbl_diag.bind("<Button-1>", lambda e: self.open_cpp_window())
        self.lbl_status_right = tk.Label(sb, bg=THEME["sidebar_bg"], fg=THEME["text_muted"], font=("Segoe UI",8)); self.lbl_status_right.pack(side=tk.RIGHT, pady=4)

        # Horizontal Ladder ribbon: tools remain grouped and visible above the canvas.
        ribbon=tk.Frame(self.root,bg=THEME["border"],padx=1,pady=1); ribbon.pack(side=tk.TOP,fill=tk.X)
        ribbon_inner=tk.Frame(ribbon,bg=THEME["panel_bg"],padx=8,pady=5); ribbon_inner.pack(fill=tk.X)
        self._ladder_tool_groups = [
            ("CHỌN & TIẾP ĐIỂM", [("👆 Chọn","SELECT"),("⌫ Xóa vùng","EMPTY"),("NO","NO"),("NC","NC"),("Cạnh lên","R_TRIG"),("Cạnh xuống","F_TRIG"),("Dây ngang","WIRE"),("Nhánh dọc","VWIRE")]),
            ("LỆNH, TIMER & TOÁN", [("Cuộn dây","COIL"),("SET","SET"),("RESET","RESET"),("Đảo bit","ALT"),("TON","TON"),("TOF","TOF"),("CTU","CTU"),("MATH","MATH"),("SCALE","SCALE"),("CMP","CMP"),("PWM","PWM"),("PLSY","PLSY"),("PLSR","PLSR")]),
        ]
        for row_index,(group_title,items) in enumerate(self._ladder_tool_groups):
            row=tk.Frame(ribbon_inner,bg=THEME["panel_bg"]); row.pack(fill=tk.X,pady=2)
            tk.Label(row,text=group_title,bg=THEME["panel_bg"],fg=THEME["text_muted"],font=("Segoe UI",7,"bold"),width=19,anchor="w").pack(side=tk.LEFT,padx=(2,5))
            for label,code in items:
                b=tk.Button(row,text=label,bg="#edf2f6",fg=THEME["text_main"],activebackground="#dce8ed",activeforeground=THEME["text_main"],
                            relief=tk.FLAT,bd=0,padx=7,pady=4,font=("Segoe UI",8),cursor="hand2",command=lambda c=code:self._select_tool(c))
                b.pack(side=tk.LEFT,padx=2); self.tool_buttons[code]=b
            if row_index==0:
                controls=tk.Frame(row,bg=THEME["panel_bg"]); controls.pack(side=tk.RIGHT,padx=(8,0))
                for t,cmd in [("+ Hàng",lambda:self.resize_rung(1,0)),("− Hàng",lambda:self.resize_rung(-1,0)),("+ Cột",lambda:self.resize_rung(0,1)),("− Cột",lambda:self.resize_rung(0,-1))]:
                    ttk.Button(controls,text=t,width=6,command=cmd).pack(side=tk.LEFT,padx=1)
                tm=ttk.Menubutton(controls,text="⚡ Mạch mẫu"); tm.pack(side=tk.LEFT,padx=(6,1))
        tmenu=tk.Menu(tm,tearoff=0)
        tmenu.add_command(label="Start / Stop tự giữ",command=lambda:self.insert_rung_template("latch"))
        tmenu.add_command(label="Timer trễ → cuộn dây",command=lambda:self.insert_rung_template("timer"))
        tm.configure(menu=tmenu)

        body = tk.Frame(self.root, bg=THEME["sidebar_bg"]); body.pack(fill=tk.BOTH, expand=True)
        cw_wrap = tk.Frame(body, bg=THEME["border"], padx=1, pady=1); cw_wrap.pack(fill=tk.BOTH, expand=True)
        self.canvas = tk.Canvas(cw_wrap, bg=THEME["panel_bg"], highlightthickness=0, takefocus=1)
        vs, hs = ttk.Scrollbar(cw_wrap, orient=tk.VERTICAL, command=self.canvas.yview), ttk.Scrollbar(cw_wrap, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        vs.pack(side=tk.RIGHT, fill=tk.Y); hs.pack(side=tk.BOTTOM, fill=tk.X); self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.canvas.bind("<ButtonPress-1>", self.on_canvas_press); self.canvas.bind("<B1-Motion>", self.on_canvas_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_canvas_release); self.canvas.bind("<Double-Button-1>", self.on_canvas_double_click)
        self.canvas.bind("<Button-3>", self.on_canvas_right_click); self.canvas.bind("<Motion>", self.on_canvas_motion)
        self.canvas.bind("<Leave>", lambda e: self.canvas.delete("hover_overlay"))
        self.canvas.bind("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-1*(e.delta/120)), "units"))
        self.canvas.bind("<Control-MouseWheel>", lambda e: self._set_zoom(self.zoom+(0.1 if e.delta>0 else -0.1)))

        self.ctx_menu = tk.Menu(self.root, tearoff=0)
        self.ctx_menu.add_command(label="✎ Sửa biến / Thông số (Enter)", command=self.edit_selected_cell)
        self.ctx_menu.add_command(label="⚡ Nối dây tới cuối Rung (W)", command=self.auto_wire_to_end)
        self.ctx_menu.add_separator(); self.ctx_menu.add_command(label="📋 Sao chép (Ctrl+C)", command=self.copy_selected)
        self.ctx_menu.add_command(label="📌 Dán (Ctrl+V)", command=self.paste_selected); self.ctx_menu.add_command(label="🗑 Xóa ô chọn (Del)", command=self.delete_selected)
        self.ctx_menu.add_separator(); self.ctx_menu.add_command(label="+ Thêm hàng vào Rung", command=lambda: self.resize_rung(1,0))
        self.ctx_menu.add_command(label="▲ Đẩy Rung lên", command=lambda: self.move_rung(-1)); self.ctx_menu.add_command(label="▼ Đẩy Rung xuống", command=lambda: self.move_rung(1))
        self.ctx_menu.add_command(label="⚡ Chèn mạch mẫu",command=self._popup_rung_templates)

    # =========================================================
    # 5 CUA SO CHUC NANG MO TU THANH CONG CU
    # =========================================================
    def open_wiring_window(self):
        if self._alive(getattr(self, "win_wiring", None)):
            self.win_wiring.deiconify(); self.win_wiring.lift(); self._draw_wiring_diagram(); return
        w = tk.Toplevel(self.root); w.title("🔌 Sơ đồ đấu dây PLC Studio"); w.geometry("1060x700"); w.minsize(760,500)
        if self.app_icon: w.iconphoto(False, self.app_icon)
        self.win_wiring = w
        bar = ttk.Frame(w, padding=6); bar.pack(fill=tk.X)
        ttk.Label(bar, text="Sơ đồ phối cảnh 3D • chân lấy từ cấu hình I/O", font=("Segoe UI",10,"bold")).pack(side=tk.LEFT)
        ttk.Button(bar, text="Cập nhật sơ đồ", command=self._draw_wiring_diagram).pack(side=tk.RIGHT, padx=4)
        ttk.Button(bar, text="Cấu hình I/O", command=self.open_io_window).pack(side=tk.RIGHT, padx=4)
        frame=ttk.Frame(w); frame.pack(fill=tk.BOTH,expand=True,padx=8,pady=(0,8))
        self.wiring_canvas=tk.Canvas(frame,bg=THEME["panel_bg"],highlightthickness=0,xscrollincrement=30,yscrollincrement=30)
        sy=ttk.Scrollbar(frame,orient=tk.VERTICAL,command=self.wiring_canvas.yview); sx=ttk.Scrollbar(frame,orient=tk.HORIZONTAL,command=self.wiring_canvas.xview)
        self.wiring_canvas.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        self.wiring_canvas.grid(row=0,column=0,sticky="nsew"); sy.grid(row=0,column=1,sticky="ns"); sx.grid(row=1,column=0,sticky="ew")
        frame.grid_rowconfigure(0,weight=1); frame.grid_columnconfigure(0,weight=1)
        self.wiring_canvas.bind("<Configure>", lambda e: self._draw_wiring_diagram())
        self._draw_wiring_diagram()

    def _draw_wiring_diagram(self):
        if not self._alive(getattr(self, "win_wiring", None)): return
        c=self.wiring_canvas; c.delete("all"); W=max(920,c.winfo_width()); H=max(460,c.winfo_height()); cfg=self.project.config
        left=[(k,str(v),cfg.tag_comments.get(k,"Digital input"),"#3b82f6") for k,v in sorted(cfg.inputs.items())]
        left += [(k,str(v),cfg.tag_comments.get(k,"Analog input"),"#14b8a6") for k,v in sorted(cfg.analogs.items())]
        right=[(k,str(v),cfg.tag_comments.get(k,"Output"),"#22c55e") for k,v in sorted(cfg.outputs.items())]
        if self.project.hmi.enabled:
            h=self.project.hmi; right += [("TFT SPI",f"CS {h.pin_cs} • DC {h.pin_dc} • RST {h.pin_rst}",h.driver,"#a78bfa"),("HMI keys",f"UP {h.btn_up} • DOWN {h.btn_down}",f"OK {h.btn_ok} • BACK {h.btn_back}","#c084fc")]
        row=58; rows=max(3,len(left),len(right)); by=128; bh=max(310,rows*row+100); height=max(H,by+bh+110); c.configure(scrollregion=(0,0,W,height))
        c.create_rectangle(0,0,W,height,fill="#eaf0f6",outline="")
        for x in range(0,W,24): c.create_line(x,0,x,height,fill="#e2e8f0")
        for y in range(0,height,24): c.create_line(0,y,W,y,fill="#e2e8f0")
        c.create_rectangle(0,0,W,82,fill="#0f172a",outline="")
        c.create_text(22,15,anchor="nw",text="PLC STUDIO  /  WIRING MAP",fill="#7dd3fc",font=("Segoe UI",9,"bold"))
        c.create_text(22,37,anchor="nw",text=cfg.mcu_name,fill="white",font=("Segoe UI",15,"bold"))
        card=220; bx=(W-270)//2; bw=270; lx=26; rx=W-card-26; depth=20; fy=by+depth
        for i,it in enumerate(left):
            cy=by+65+i*row+21; ty=fy+76+i*row; c.create_line(lx+card,cy,bx-32,cy,bx-32,ty,bx,ty,fill=it[3],width=3,joinstyle="round",arrow=tk.LAST)
        for i,it in enumerate(right):
            cy=by+65+i*row+21; ty=fy+76+i*row; c.create_line(bx+bw,ty,bx+bw+32,ty,bx+bw+32,cy,rx,cy,fill=it[3],width=3,joinstyle="round",arrow=tk.LAST)
        # Extruded board faces and chip provide a clear 3D perspective.
        c.create_polygon(bx+8,by+depth+10,bx+bw+depth+8,by+depth+10,bx+bw+depth+8,by+bh+depth+10,bx+8,by+bh+depth+10,fill="#94a3b8",outline="")
        c.create_polygon(bx,by,bx+depth,by-depth,bx+bw+depth,by-depth,bx+bw,by,fill="#3b82f6",outline="#1e3a8a",width=2)
        c.create_polygon(bx+bw,by,bx+bw+depth,by-depth,bx+bw+depth,by+bh-depth,bx+bw,by+bh,fill="#1e3a8a",outline="#172554",width=2)
        c.create_rectangle(bx,by,bx+bw,by+bh,fill="#172554",outline="#0f172a",width=2)
        c.create_rectangle(bx+14,by+14,bx+bw-14,by+72,fill="#1e3a8a",outline="#60a5fa")
        c.create_text(bx+bw//2,by+31,text=cfg.mcu_name,fill="white",font=("Segoe UI",10,"bold")); c.create_text(bx+bw//2,by+52,text="GPIO / ADC / PWM",fill="#bfdbfe",font=("Segoe UI",8))
        cx,cy,cw,ch=bx+76,by+110,bw-120,104
        c.create_rectangle(cx+5,cy+5,cx+cw+5,cy+ch+5,fill="#0b1220",outline=""); c.create_rectangle(cx,cy,cx+cw,cy+ch,fill="#111827",outline="#38bdf8",width=2)
        c.create_text(cx+cw//2,cy+43,text="MCU",fill="#e2e8f0",font=("Consolas",15,"bold")); c.create_text(cx+cw//2,cy+68,text="LADDER • I/O",fill="#94a3b8",font=("Segoe UI",8))
        for n in range(7):
            yy=cy+13+n*12; c.create_line(cx-9,yy,cx,yy,fill="#cbd5e1",width=3); c.create_line(cx+cw,yy,cx+cw+9,yy,fill="#cbd5e1",width=3)
        def card_draw(x,y,it):
            tag,pin,desc,col=it; h=44; d=9
            c.create_polygon(x+5,y+d+6,x+card+5,y+d+6,x+card+5,y+h+d+6,x+5,y+h+d+6,fill="#94a3b8",outline="")
            c.create_polygon(x,y,x+d,y-d,x+card+d,y-d,x+card,y,fill="#f8fafc",outline=col)
            c.create_polygon(x+card,y,x+card+d,y-d,x+card+d,y+h-d,x+card,y+h,fill="#cbd5e1",outline=col)
            c.create_rectangle(x,y,x+card,y+h,fill="white",outline=col,width=2); c.create_oval(x+10,y+16,x+20,y+26,fill=col,outline="")
            c.create_text(x+28,y+12,anchor="w",text=f"{tag} → {pin}",fill="#0f172a",font=("Consolas",9,"bold")); c.create_text(x+28,y+31,anchor="w",text=desc[:30],fill="#64748b",font=("Segoe UI",8))
        for i,it in enumerate(left): card_draw(lx,by+65+i*row,it)
        for i,it in enumerate(right): card_draw(rx,by+65+i*row,it)
        for i,it in enumerate(left):
            py=fy+76+i*row; c.create_oval(bx-5,py-5,bx+5,py+5,fill=it[3],outline="white"); c.create_text(bx+12,py,text=it[0],anchor="w",fill="#dbeafe",font=("Consolas",8,"bold"))
        for i,it in enumerate(right):
            py=fy+76+i*row; c.create_oval(bx+bw-5,py-5,bx+bw+5,py+5,fill=it[3],outline="white"); c.create_text(bx+bw-12,py,text=it[0],anchor="e",fill="#dbeafe",font=("Consolas",8,"bold"))
        for i,(title,col) in enumerate((("Digital IN","#3b82f6"),("Analog IN","#14b8a6"),("Output","#22c55e"),("HMI/SPI","#a78bfa"))):
            x=max(22,W-430)+i*100; c.create_line(x,27,x+22,27,fill=col,width=4); c.create_text(x+28,27,anchor="w",text=title,fill="#e2e8f0",font=("Segoe UI",8,"bold"))
        c.create_text(22,by+bh+62,anchor="nw",text="SƠ ĐỒ THAM KHẢO • Dây màu nối nhóm I/O tới chân đã cấu hình.",fill="#0f172a",font=("Segoe UI",9,"bold"))
        c.create_text(22,by+bh+83,anchor="nw",text="Đối chiếu pinout, điện áp và mass chung của module trước khi đấu nối hoặc cấp nguồn.",fill="#475569",font=("Segoe UI",9))

    def open_hmi_window(self):
        if self._alive(self.win_hmi): self.win_hmi.deiconify(); self.win_hmi.lift(); return
        w = tk.Toplevel(self.root); w.title("🎨 HMI Studio — Thiết kế TFT"); w.geometry("1120x760"); w.minsize(900, 620)
        if self.app_icon: w.iconphoto(False, self.app_icon)
        self.win_hmi = w
        th = ttk.Frame(w, padding=6); th.pack(fill=tk.BOTH, expand=True)

        ht = ttk.Frame(th,padding=(8,6)); ht.pack(side=tk.TOP, fill=tk.X, pady=(0,4))
        self.v_hmi_en = tk.BooleanVar(value=self.project.hmi.enabled)
        ttk.Checkbutton(ht, text="Bật HMI TFT", variable=self.v_hmi_en, command=self._on_hmi_setting_change).pack(side=tk.LEFT)
        self.v_hmi_drv = tk.StringVar(value=self.project.hmi.driver)
        cbd = ttk.Combobox(ht, textvariable=self.v_hmi_drv, values=list(TFT_PROFILES), state="readonly", width=27); cbd.pack(side=tk.LEFT, padx=4)
        cbd.bind("<<ComboboxSelected>>", lambda e: self._on_hmi_setting_change())
        ttk.Label(ht, text="| TFT SPI phổ biến", foreground="#0f766e").pack(side=tk.LEFT, padx=(3,2))
        self.v_hmi_page_sel = tk.StringVar(); self.cb_hmi_page = ttk.Combobox(ht, textvariable=self.v_hmi_page_sel, state="readonly", width=15); self.cb_hmi_page.pack(side=tk.LEFT, padx=2)
        self.cb_hmi_page.bind("<<ComboboxSelected>>", self._on_hmi_page_select)
        for t, c in [("✎ Đổi tên",self._rename_hmi_page),("+ Trang",self._add_hmi_page),("▣ Nhân bản",self._duplicate_hmi_page),("− Trang",self._del_hmi_page),("🎨 Nền",self._pick_hmi_page_bg)]:
            ttk.Button(ht, text=t, command=c).pack(side=tk.LEFT, padx=2)

        ha = ttk.Frame(th,padding=(8,5)); ha.pack(side=tk.TOP, fill=tk.X, pady=(0,3))
        al = [("Chữ (LABEL)","LABEL"),("Đèn (LAMP)","LAMP"),("Số đọc (NUM_DISP)","NUM_DISP"),("Chỉnh số (NUM_EDIT)","NUM_EDIT"),("Nút nhấn (BTN)","BTN"),
              ("Thanh đo (BAR)","BAR"),("Đồng hồ (GAUGE)","GAUGE"),("Biểu đồ (CHART)","CHART"),("Chữ ON/OFF (SWITCH)","SWITCH_TEXT"),("Icon (ICON)","ICON"),("Khung (RECT)","RECT")]
        self._hmi_add_map = dict(al); self.cb_hmi_add = ttk.Combobox(ha, values=[k for k,_ in al], state="readonly", width=21); self.cb_hmi_add.set("Nút nhấn (BTN)"); self.cb_hmi_add.pack(side=tk.LEFT, padx=(0,3))
        for t, c in [("+ Thêm",self._add_selected_hmi_widget),("Nhân bản",self._dup_hmi_widget),("✎ Sửa",lambda:self._on_hmi_canvas_dblclick(None)),("✕ Xóa",self._del_hmi_widget)]:
            ttk.Button(ha, text=t, command=c).pack(side=tk.LEFT, padx=2)

        ttk.Separator(ha,orient=tk.VERTICAL).pack(side=tk.LEFT,fill=tk.Y,padx=7)
        ttk.Label(ha,text="Mẫu:").pack(side=tk.LEFT)
        self.v_hmi_template=tk.StringVar(value="Dashboard hiện đại")
        ttk.Combobox(ha,textvariable=self.v_hmi_template,values=("Dashboard hiện đại","Điều khiển bơm","Giám sát nhiệt độ"),state="readonly",width=20).pack(side=tk.LEFT,padx=4)
        ttk.Button(ha,text="Dùng mẫu",command=self._apply_hmi_template).pack(side=tk.LEFT,padx=2)

        layout=ttk.Frame(th,padding=(8,0,8,5)); layout.pack(fill=tk.X)
        self.v_hmi_grid=tk.BooleanVar(value=True)
        ttk.Checkbutton(layout,text="Lưới 16 px",variable=self.v_hmi_grid,command=self._redraw_hmi_tft).pack(side=tk.LEFT)
        ttk.Label(layout,text="Căn giữa:").pack(side=tk.LEFT,padx=(14,4))
        ttk.Button(layout,text="Ngang",command=lambda:self._center_hmi_widget("x")).pack(side=tk.LEFT,padx=2)
        ttk.Button(layout,text="Dọc",command=lambda:self._center_hmi_widget("y")).pack(side=tk.LEFT,padx=2)
        ttk.Label(layout,text="Kéo để di chuyển • kéo góc để đổi cỡ • nhấp đúp để sửa",foreground="#64748b").pack(side=tk.RIGHT)

        hpb = ttk.LabelFrame(th, text="Chân TFT (SPI) & 4 Nút nhấn (INPUT_PULLUP)", padding=4); hpb.pack(side=tk.BOTTOM, fill=tk.X, pady=(2,0))
        self.v_tft_cs,self.v_tft_dc,self.v_tft_rst = tk.StringVar(),tk.StringVar(),tk.StringVar()
        self.v_btn_up,self.v_btn_down,self.v_btn_ok,self.v_btn_back = tk.StringVar(),tk.StringVar(),tk.StringVar(),tk.StringVar()
        rs = ttk.Frame(hpb); rs.pack(fill=tk.X, pady=1)
        for l, v in [("CS:",self.v_tft_cs),("DC:",self.v_tft_dc),("RST:",self.v_tft_rst),("UP:",self.v_btn_up),("DN:",self.v_btn_down),("OK:",self.v_btn_ok),("BK:",self.v_btn_back)]:
            ttk.Label(rs,text=l).pack(side=tk.LEFT,padx=(3,0)); ttk.Entry(rs,textvariable=v,width=4).pack(side=tk.LEFT,padx=(0,4))
        ttk.Button(rs,text="Lưu chân",command=self._on_hmi_setting_change).pack(side=tk.RIGHT)

        bhw = ttk.LabelFrame(th, text="4 Nút nhấn thao tác TFT (Khi Mô phỏng)", padding=4); bhw.pack(side=tk.BOTTOM, fill=tk.X, pady=3)
        for l, k, col in [("▲ UP","UP","#1e293b"),("▼ DOWN","DOWN","#1e293b"),("● OK","OK","#2563eb"),("↩ BACK","BACK","#475569")]:
            tk.Button(bhw,text=l,bg=col,fg="white",font=("Segoe UI",8,"bold"),relief=tk.FLAT,pady=5,cursor="hand2",command=lambda key=k:self._on_hmi_hw_key(key)).pack(side=tk.LEFT,expand=True,fill=tk.X,padx=2)

        hm_pane = ttk.PanedWindow(th, orient=tk.HORIZONTAL); hm_pane.pack(side=tk.TOP, fill=tk.BOTH, expand=True, pady=2)
        self.hmi_stage = tk.Frame(hm_pane, bg="#dbe4ee", padx=18, pady=18); hm_pane.add(self.hmi_stage, weight=4); self.hmi_stage.bind("<Configure>", self._on_hmi_stage_resize)
        bezel=tk.Frame(self.hmi_stage,bg="#0b1220",padx=10,pady=10,bd=2,relief=tk.RIDGE); bezel.place(relx=0.5,rely=0.5,anchor="center")
        tk.Label(bezel,text="PLC STUDIO  •  TFT PREVIEW",bg="#0b1220",fg="#94a3b8",font=("Segoe UI",8,"bold")).pack(fill=tk.X,pady=(0,5))
        bz = tk.Frame(bezel, bg="#020617", padx=4, pady=4); bz.pack()
        self.hmi_canvas = tk.Canvas(bz, width=320, height=240, bg="#0f172a", highlightthickness=1, highlightbackground="#334155"); self.hmi_canvas.pack()
        self.hmi_canvas.bind("<ButtonPress-1>",self._on_hmi_canvas_press); self.hmi_canvas.bind("<B1-Motion>",self._on_hmi_canvas_drag)
        self.hmi_canvas.bind("<ButtonRelease-1>",self._on_hmi_canvas_release); self.hmi_canvas.bind("<Double-Button-1>",self._on_hmi_canvas_dblclick); self.hmi_canvas.bind("<Motion>",self._on_hmi_canvas_motion)
        self.hmi_canvas.bind("<Button-3>",self._show_hmi_context_menu); self.hmi_canvas.bind("<Control-d>",lambda e:(self._dup_hmi_widget(),"break")[1]); self.hmi_canvas.bind("<Delete>",lambda e:(self._del_hmi_widget(),"break")[1])

        wlf = ttk.LabelFrame(hm_pane, text="Lớp (Trên = Trước)", padding=4); hm_pane.add(wlf, weight=2)
        lw = ttk.Frame(wlf); lw.pack(fill=tk.BOTH, expand=True); lscr = ttk.Scrollbar(lw, orient=tk.VERTICAL)
        self.hmi_list = tk.Listbox(lw, font=("Segoe UI",9), bg="#fff", fg="#1e293b", exportselection=False, yscrollcommand=lscr.set, activestyle="none", selectbackground="#2563eb", selectforeground="#fff", relief=tk.FLAT, highlightthickness=1, highlightbackground="#cbd5e1")
        lscr.configure(command=self.hmi_list.yview); lscr.pack(side=tk.RIGHT, fill=tk.Y); self.hmi_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.hmi_list.bind("<<ListboxSelect>>",self._on_hmi_list_select); self.hmi_list.bind("<Double-Button-1>",self._on_hmi_canvas_dblclick); self.hmi_list.bind("<Delete>",lambda e:self._del_hmi_widget()); self.hmi_list.bind("<Control-d>",lambda e:(self._dup_hmi_widget(),"break")[1])
        lb2 = ttk.Frame(wlf); lb2.pack(fill=tk.X, pady=(4,2))
        ttk.Button(lb2,text="▲ Lên trước",command=lambda:self._move_hmi_z(1)).pack(side=tk.LEFT,expand=True,fill=tk.X,padx=(0,2))
        ttk.Button(lb2,text="▼ Ra sau",command=lambda:self._move_hmi_z(-1)).pack(side=tk.LEFT,expand=True,fill=tk.X,padx=(2,0))
        self.lbl_hmi_coords = tk.Label(wlf, text="", bg="#e2e8f0", fg="#334155", font=("Consolas",8), pady=3, padx=4, anchor="w"); self.lbl_hmi_coords.pack(fill=tk.X, pady=(2,0))
        self._sync_hmi_ui_from_project()

    def open_sim_window(self):
        if self._alive(self.win_sim): self.win_sim.deiconify(); self.win_sim.lift(); return
        w = tk.Toplevel(self.root); w.title("▶ PLC Simulator — Mô phỏng & Giám sát"); w.geometry("520x680"); w.minsize(420, 540)
        if self.app_icon: w.iconphoto(False, self.app_icon)
        self.win_sim = w
        ts = ttk.Frame(w, padding=10); ts.pack(fill=tk.BOTH, expand=True)
        self.sim_banner = tk.Label(ts, text="● ĐANG DỪNG", bg="#e0f2fe", fg="#0c4a6e", font=("Segoe UI",10,"bold"), pady=9, padx=12, anchor="w",relief=tk.FLAT); self.sim_banner.pack(fill=tk.X, pady=(0,7))
        self.sim_di_frame = ttk.LabelFrame(ts, text="01  •  Ngõ vào số  —  bấm để bật/tắt", padding=7); self.sim_di_frame.pack(fill=tk.X, pady=4)
        self.sim_ai_frame = ttk.LabelFrame(ts, text="02  •  Ngõ vào Analog", padding=7); self.sim_ai_frame.pack(fill=tk.X, pady=4)
        self.sim_led_frame = ttk.LabelFrame(ts, text="03  •  Ngõ ra Y", padding=7); self.sim_led_frame.pack(fill=tk.X, pady=4)
        wf = ttk.LabelFrame(ts, text="04  •  Watch & Force — Offline / Online", padding=7); wf.pack(fill=tk.BOTH, expand=True, pady=4)
        fr = ttk.Frame(wf); fr.pack(fill=tk.X, pady=(0,3))
        self.v_watch_filter, self.v_force_var, self.v_force_val = tk.StringVar(), tk.StringVar(value="D0"), tk.StringVar(value="500")
        ttk.Label(fr,text="🔍Lọc:").pack(side=tk.LEFT); ttk.Entry(fr,textvariable=self.v_watch_filter,width=8).pack(side=tk.LEFT,padx=3)
        ttk.Label(fr,text="Ép:").pack(side=tk.LEFT,padx=(6,1)); ttk.Entry(fr,textvariable=self.v_force_var,width=5).pack(side=tk.LEFT)
        ttk.Label(fr,text="=").pack(side=tk.LEFT); ttk.Entry(fr,textvariable=self.v_force_val,width=6).pack(side=tk.LEFT,padx=2)
        ttk.Button(fr,text="Ghi",width=4,command=self._force_sim_var).pack(side=tk.LEFT,padx=2)
        self.sim_watch_text = scrolledtext.ScrolledText(wf, font=("Consolas",9), state="disabled", bg="#0f172a", fg="#e2e8f0", relief=tk.FLAT, padx=6, pady=5); self.sim_watch_text.pack(fill=tk.BOTH, expand=True)
        self._rebuild_sim_controls()
        if self.sim_running: self.sim_banner.configure(text="● ĐANG CHẠY MÔ PHỎNG", bg="#dcfce7", fg="#166534")
        elif self.online_running: self.sim_banner.configure(text=f"● ONLINE ({self.project.config.port} @ 115200)", bg="#dbeafe", fg="#1e40af")
        self._update_sim_watch()

    def open_cpp_window(self):
        if self._alive(self.win_cpp): self.win_cpp.deiconify(); self.win_cpp.lift(); return
        w = tk.Toplevel(self.root); w.title("</> Mã nguồn C++ & Kiểm tra lỗi"); w.geometry("760x640"); w.minsize(520, 420)
        if self.app_icon: w.iconphoto(False, self.app_icon)
        self.win_cpp = w
        tc = ttk.Frame(w, padding=8); tc.pack(fill=tk.BOTH, expand=True)
        ttk.Button(tc,text="Mở code sinh ra trong VS Code...",command=self.open_generated_code_in_vscode).pack(anchor="e",pady=(0,5))
        self.warn_label = tk.Label(tc, justify=tk.LEFT, anchor="w", wraplength=720, font=("Segoe UI",9,"bold"), padx=8, pady=6); self.warn_label.pack(fill=tk.X, pady=(0,6))
        self.cpp_text = scrolledtext.ScrolledText(tc, font=("Consolas",10), wrap=tk.NONE, bg=THEME["code_bg"], fg=THEME["code_fg"], insertbackground="#fff", relief=tk.FLAT, padx=8, pady=8); self.cpp_text.pack(fill=tk.BOTH, expand=True)
        for tg, fg, bd in [("comment","#6a9955",False),("preproc","#c586c0",False),("keyword","#569cd6",True),("api","#4ec9b0",False),("number","#b5cea8",False)]:
            self.cpp_text.tag_configure(tg, foreground=fg, font=("Consolas",10,"bold") if bd else ("Consolas",10))
        self._populate_cpp_win()

    def open_generated_code_in_vscode(self):
        code,_=transpile_to_cpp(self.project)
        path=filedialog.asksaveasfilename(parent=self.root,title="Lưu code trước khi mở VS Code",defaultextension=".ino",initialfile="plc_sketch.ino",filetypes=[("Arduino Sketch","*.ino"),("C++ source","*.cpp")])
        if not path: return
        try:
            with open(path,"w",encoding="utf-8",newline="\n") as f: f.write(code)
            candidates=[os.path.join(os.environ.get("LOCALAPPDATA",""),"Programs","Microsoft VS Code","Code.exe"),os.path.join(os.environ.get("ProgramFiles","C:\\Program Files"),"Microsoft VS Code","Code.exe"),os.path.join(os.environ.get("ProgramFiles(x86)","C:\\Program Files (x86)"),"Microsoft VS Code","Code.exe")]
            exe=next((p for p in candidates if p and os.path.isfile(p)),"") or shutil.which("Code.exe")
            if not exe: messagebox.showerror("Không tìm thấy VS Code",f"Code đã lưu tại:\n{path}\n\nCài VS Code hoặc kiểm tra đường dẫn Code.exe.",parent=self.root); return
            subprocess.Popen([exe,"--reuse-window",path],close_fds=True)
        except Exception as e: messagebox.showerror("Không mở được VS Code",f"Code đã lưu tại:\n{path}\n\n{e}",parent=self.root)

    def open_help_window(self):
        if self._alive(self.win_help): self.win_help.deiconify(); self.win_help.lift(); return
        w=tk.Toplevel(self.root); w.title("Help / Trợ giúp — lỗi thường gặp"); w.geometry("820x520"); w.minsize(650,400); self.win_help=w
        outer=ttk.Frame(w,padding=10); outer.pack(fill=tk.BOTH,expand=True)
        ttk.Label(outer,text="Tra cứu lỗi thường gặp",font=("Segoe UI",12,"bold")).pack(anchor="w")
        query=tk.StringVar(); sf=ttk.Frame(outer); sf.pack(fill=tk.X,pady=7); ttk.Label(sf,text="Tìm lỗi:").pack(side=tk.LEFT); ttk.Entry(sf,textvariable=query).pack(side=tk.LEFT,fill=tk.X,expand=True,padx=6)
        pane=ttk.Panedwindow(outer,orient=tk.HORIZONTAL); pane.pack(fill=tk.BOTH,expand=True)
        left,right=ttk.Frame(pane),ttk.Frame(pane); pane.add(left,weight=1); pane.add(right,weight=3)
        tree=ttk.Treeview(left,columns=("title",),show="headings",selectmode="browse"); tree.heading("title",text="Chủ đề"); tree.column("title",width=225); tree.pack(fill=tk.BOTH,expand=True)
        detail=scrolledtext.ScrolledText(right,wrap=tk.WORD,font=("Segoe UI",10),padx=10,pady=10,state=tk.DISABLED); detail.pack(fill=tk.BOTH,expand=True)
        def show(_=None):
            if not tree.selection(): return
            a=TROUBLESHOOTING_ITEMS[int(tree.selection()[0])]
            text=f"{a[0]}\n\nDấu hiệu\n{a[1]}\n\nNguyên nhân\n{a[2]}\n\nCách khắc phục\n{a[3]}"
            detail.configure(state=tk.NORMAL); detail.delete("1.0",tk.END); detail.insert("1.0",text); detail.configure(state=tk.DISABLED)
        def refresh(*_):
            term=query.get().casefold().strip(); tree.delete(*tree.get_children())
            for i,a in enumerate(TROUBLESHOOTING_ITEMS):
                if not term or term in " ".join(a).casefold(): tree.insert("",tk.END,iid=str(i),values=(a[0],))
            kids=tree.get_children()
            if kids: tree.selection_set(kids[0]); show()
            else:
                detail.configure(state=tk.NORMAL); detail.delete("1.0",tk.END); detail.insert("1.0","Không tìm thấy lỗi. Thử từ khóa khác."); detail.configure(state=tk.DISABLED)
        tree.bind("<<TreeviewSelect>>",show); query.trace_add("write",refresh); refresh()

    def open_library_manager(self):
        if self._alive(self.win_libraries): self.win_libraries.deiconify(); self.win_libraries.lift(); return
        w=tk.Toplevel(self.root); w.title("Quản lý thư viện Arduino"); w.geometry("760x470"); w.minsize(620,380); self.win_libraries=w
        outer=ttk.Frame(w,padding=10); outer.pack(fill=tk.BOTH,expand=True); libdir=_arduino_library_dir()
        ttk.Label(outer,text="Thêm thư viện từ thư mục đã giải nén hoặc ZIP. Yêu cầu library.properties ở gốc thư viện.",wraplength=720).pack(anchor="w")
        ttk.Label(outer,text=f"Thư mục đang dùng: {libdir}",wraplength=720,foreground="#475569").pack(anchor="w",pady=5)
        tree=ttk.Treeview(outer,columns=("name","version"),show="headings",selectmode="browse")
        tree.heading("name",text="Thư viện"); tree.heading("version",text="Phiên bản"); tree.column("name",width=460); tree.column("version",width=150); tree.pack(fill=tk.BOTH,expand=True)
        status=tk.StringVar(); ttk.Label(outer,textvariable=status).pack(anchor="w",pady=4)
        def refresh():
            tree.delete(*tree.get_children())
            try: os.makedirs(libdir,exist_ok=True)
            except OSError as e: status.set(str(e)); return
            for folder in sorted(os.listdir(libdir),key=str.casefold):
                full=os.path.join(libdir,folder)
                if not os.path.isdir(full): continue
                version=""
                try:
                    _arduino_library_name(full)
                    with open(os.path.join(full,"library.properties"),encoding="utf-8-sig") as f:
                        version=next((ln.partition("=")[2].strip() for ln in f if ln.startswith("version=")),"")
                except (OSError,ValueError): version="Không hợp lệ"
                tree.insert("",tk.END,iid=folder,values=(folder,version))
            status.set(f"{len(tree.get_children())} thư viện trong danh sách.")
        def install(source,is_zip=False):
            if not source: return
            stage_root=None; backup=None; target=None
            try:
                os.makedirs(libdir,exist_ok=True); stage_root=tempfile.mkdtemp(prefix=".plc_stage_",dir=libdir); stage=os.path.join(stage_root,"library"); os.makedirs(stage)
                if not is_zip:
                    shutil.rmtree(stage); shutil.copytree(source,stage)
                else:
                    with zipfile.ZipFile(source) as archive:
                        members=[]
                        for info in archive.infolist():
                            p=info.filename.replace("\\","/"); parts=p.split("/")
                            if p.startswith("/") or re.match(r"^[A-Za-z]:",p) or ".." in parts: raise ValueError("ZIP chứa đường dẫn không an toàn.")
                            if p: members.append((info,p.rstrip("/")))
                        props=[p for _,p in members if p.split("/")[-1].casefold()=="library.properties"]
                        if not props: raise ValueError("ZIP không có library.properties.")
                        prop=min(props,key=lambda p:(p.count("/"),len(p))); prefix=prop.rsplit("/",1)[0]+"/" if "/" in prop else ""
                        for info,p in members:
                            if prefix and not p.startswith(prefix): continue
                            rel=p[len(prefix):] if prefix else p
                            if not rel: continue
                            parts=rel.split("/")
                            if any(x in ("",".","..") for x in parts): raise ValueError("Tên đường dẫn trong ZIP không hợp lệ.")
                            if ((info.external_attr>>16)&0o170000)==0o120000: continue
                            dest=os.path.join(stage,*parts)
                            if info.is_dir(): os.makedirs(dest,exist_ok=True)
                            else:
                                os.makedirs(os.path.dirname(dest),exist_ok=True)
                                with archive.open(info) as src,open(dest,"wb") as dst: shutil.copyfileobj(src,dst)
                name=_arduino_library_name(stage); target=os.path.join(libdir,name)
                if os.path.exists(target):
                    if not messagebox.askyesno("Thay thư viện?",f"'{name}' đã có. Thay bằng bản vừa chọn?",parent=w): return
                    backup=os.path.join(stage_root,"previous"); os.replace(target,backup)
                try: os.replace(stage,target)
                except Exception:
                    if backup and os.path.exists(backup): os.replace(backup,target)
                    raise
                status.set(f"Đã thêm thư viện {name}."); refresh()
            except (OSError,ValueError,zipfile.BadZipFile) as e: messagebox.showerror("Không thể thêm thư viện",str(e),parent=w)
            finally:
                if stage_root and os.path.isdir(stage_root): shutil.rmtree(stage_root,ignore_errors=True)
        def add_folder(): install(filedialog.askdirectory(title="Chọn thư mục thư viện",parent=w))
        def add_zip(): install(filedialog.askopenfilename(title="Chọn ZIP thư viện",parent=w,filetypes=[("ZIP","*.zip")]),True)
        def remove():
            if not tree.selection(): return
            name=tree.selection()[0]; target=os.path.abspath(os.path.join(libdir,name))
            if os.path.dirname(target)!=os.path.abspath(libdir): return
            if messagebox.askyesno("Xóa thư viện",f"Xóa '{name}' khỏi PLC Studio?",parent=w):
                try: shutil.rmtree(target); refresh()
                except OSError as e: messagebox.showerror("Không thể xóa",str(e),parent=w)
        bar=ttk.Frame(outer); bar.pack(fill=tk.X,pady=(7,0))
        ttk.Button(bar,text="Thêm thư mục...",command=add_folder).pack(side=tk.LEFT,padx=2); ttk.Button(bar,text="Thêm ZIP...",command=add_zip).pack(side=tk.LEFT,padx=2)
        ttk.Button(bar,text="Xóa thư viện",command=remove).pack(side=tk.LEFT,padx=2); ttk.Button(bar,text="Làm mới",command=refresh).pack(side=tk.RIGHT)
        refresh()

    def open_io_window(self):
        if self._alive(self.win_io): self.win_io.deiconify(); self.win_io.lift(); return
        w = tk.Toplevel(self.root); w.title("⚙ Cấu hình Vi điều khiển, Chân I/O & Trình nạp"); w.geometry("560x640"); w.minsize(460, 500)
        if self.app_icon: w.iconphoto(False, self.app_icon)
        self.win_io = w
        tcfg = ttk.Frame(w, padding=8); tcfg.pack(fill=tk.BOTH, expand=True)
        mb = ttk.LabelFrame(tcfg, text="Vi điều khiển, EEPROM & Trình nạp (Fix COM)", padding=7); mb.pack(fill=tk.X, pady=(0,6))
        c = self.project.config
        self.var_mcu, self.var_fqbn, self.var_scan = tk.StringVar(value=c.mcu_name), tk.StringVar(value=c.fqbn), tk.StringVar(value=str(c.scan_ms))
        self.var_act_low, self.var_ret_en, self.var_ret_regs, self.var_online_en = tk.BooleanVar(value=c.input_active_low), tk.BooleanVar(value=c.retentive_enabled), tk.StringVar(value=c.retentive_regs), tk.BooleanVar(value=c.online_mon_enabled)
        self.var_avrdude, self.var_baud = tk.StringVar(value=c.avrdude_path), tk.StringVar(value=c.upload_baud or "Auto")

        cbm = ttk.Combobox(mb, textvariable=self.var_mcu, values=list(MCU_PROFILES), state="readonly"); cbm.pack(fill=tk.X, pady=2); cbm.bind("<<ComboboxSelected>>", self.on_mcu_selected)
        self.lbl_mcu_hint = tk.Label(mb, text=MCU_PROFILES.get(c.mcu_name, MCU_PROFILES["Tùy chỉnh (Custom FQBN)"])["hint"], bg="#eff6ff", fg="#1e40af", font=("Segoe UI",8), padx=6, pady=3, anchor="w", wraplength=500); self.lbl_mcu_hint.pack(fill=tk.X, pady=2)
        rf1 = ttk.Frame(mb); rf1.pack(fill=tk.X, pady=2)
        ttk.Label(rf1,text="FQBN:",width=6).pack(side=tk.LEFT); ttk.Entry(rf1,textvariable=self.var_fqbn).pack(side=tk.LEFT,fill=tk.X,expand=True,padx=(0,6))
        ttk.Label(rf1,text="Quét(ms):").pack(side=tk.LEFT); ttk.Entry(rf1,textvariable=self.var_scan,width=5).pack(side=tk.LEFT,padx=2)
        ttk.Label(rf1,text="Baud:").pack(side=tk.LEFT); ttk.Combobox(rf1,textvariable=self.var_baud,values=("Auto","115200","57600","19200"),state="readonly",width=7).pack(side=tk.LEFT)
        rf2 = ttk.Frame(mb); rf2.pack(fill=tk.X, pady=2)
        ttk.Checkbutton(rf2,text="EEPROM mất điện:",variable=self.var_ret_en,command=self.apply_io_win_config).pack(side=tk.LEFT); ttk.Entry(rf2,textvariable=self.var_ret_regs,width=14).pack(side=tk.LEFT,padx=3)
        ttk.Checkbutton(rf2,text="INPUT_PULLUP",variable=self.var_act_low,command=self.apply_io_win_config).pack(side=tk.LEFT,padx=4)
        ttk.Checkbutton(rf2,text="Online 115200",variable=self.var_online_en,command=self.apply_io_win_config).pack(side=tk.LEFT)
        rf4 = ttk.Frame(mb); rf4.pack(fill=tk.X, pady=2)
        ttk.Label(rf4,text="avrdude.exe:").pack(side=tk.LEFT); ttk.Entry(rf4,textvariable=self.var_avrdude).pack(side=tk.LEFT,fill=tk.X,expand=True,padx=3)
        ttk.Button(rf4,text="Tìm",width=5,command=self._auto_find_avrdude).pack(side=tk.LEFT,padx=1); ttk.Button(rf4,text="...",width=3,command=self._browse_avrdude).pack(side=tk.LEFT)
        ttk.Button(mb,text="Áp dụng cấu hình",command=self.apply_io_win_config).pack(anchor=tk.W,pady=(3,0))
        ttk.Button(mb,text="📚 Quản lý thư viện Arduino...",command=self.open_library_manager).pack(anchor=tk.W,pady=(4,0))

        iob = ttk.LabelFrame(tcfg, text="Cấu hình chân I/O & Nhãn chú thích", padding=7); iob.pack(fill=tk.BOTH, expand=True)
        self.io_tree = ttk.Treeview(iob, columns=("var","mode","pin","cmt"), show="headings", height=7)
        for col, h, wd in [("var","Biến",70),("mode","Loại",90),("pin","Chân GPIO",85),("cmt","Chú thích",180)]:
            self.io_tree.heading(col,text=h); self.io_tree.column(col,width=wd,anchor="center"if col!="cmt"else"w")
        self.io_tree.tag_configure("odd",background="#f8fafc"); self.io_tree.tag_configure("even",background="#fff")
        self.io_tree.pack(fill=tk.BOTH, expand=True); self.io_tree.bind("<<TreeviewSelect>>", self.on_io_select)
        eio = ttk.Frame(iob, padding=(0,5,0,0)); eio.pack(fill=tk.X)
        self.v_io_var,self.v_io_type,self.v_io_pin,self.v_io_cmt = tk.StringVar(value="X3"),tk.StringVar(value="INPUT"),tk.StringVar(value="7"),tk.StringVar(value="")
        for i,(l,v,wd) in enumerate([("Biến:",self.v_io_var,7),("Loại:",None,10),("Chân:",self.v_io_pin,6),("Nhãn:",self.v_io_cmt,15)]):
            ttk.Label(eio,text=l).grid(row=0,column=i*2,padx=1)
            if v is not None: ttk.Entry(eio,textvariable=v,width=wd).grid(row=0,column=i*2+1,padx=2)
            else: ttk.Combobox(eio,textvariable=self.v_io_type,values=("INPUT","OUTPUT","ANALOG_IN"),state="readonly",width=wd).grid(row=0,column=i*2+1,padx=2)
        iob2 = ttk.Frame(iob, padding=(0,5,0,0)); iob2.pack(fill=tk.X)
        ttk.Button(iob2,text="+ Thêm / Cập nhật",command=self.add_or_update_io).pack(side=tk.LEFT,padx=2)
        ttk.Button(iob2,text="- Xóa chân",command=self.delete_selected_io).pack(side=tk.LEFT,padx=2)
        self._sync_io_table()

    def open_log_window(self):
        if self._alive(self.win_log): self.win_log.deiconify(); self.win_log.lift(); return
        w = tk.Toplevel(self.root); w.title("📋 Nhật ký Biên dịch & Nạp Code"); w.geometry("680x420")
        if self.app_icon: w.iconphoto(False, self.app_icon)
        self.win_log = w
        f = ttk.Frame(w, padding=6); f.pack(fill=tk.BOTH, expand=True)
        tb = ttk.Frame(f); tb.pack(fill=tk.X, pady=(0,4))
        ttk.Button(tb,text="Quét Board & Cổng COM",command=self.refresh_com_ports).pack(side=tk.LEFT)
        ttk.Button(tb,text="Help / Trợ giúp",command=self.open_help_window).pack(side=tk.LEFT,padx=(6,0))
        ttk.Button(tb,text="Xóa Log",command=lambda:self.log_text.delete("1.0",tk.END)).pack(side=tk.RIGHT)
        self.log_text = scrolledtext.ScrolledText(f, font=("Consolas",9), bg="#0f172a", fg="#e2e8f0", relief=tk.FLAT, padx=8, pady=8); self.log_text.pack(fill=tk.BOTH, expand=True)

    # =========================================================
    # QUAN LY LOGIC & SU KIEN
    # =========================================================
    def _on_top_port_change(self):
        self.project.config.port = self.var_port.get().strip()
        self._save_local_settings(); self._update_status_bar()

    def export_app_logo_ico(self):
        p = filedialog.asksaveasfilename(defaultextension=".ico", initialfile="plc_logo.ico", filetypes=[("Windows Icon","*.ico")])
        if p: export_logo_ico(p, 32); messagebox.showinfo("Thành công", f"Đã xuất Logo ra:\n{p}")

    def _auto_find_avrdude(self):
        f = find_arduino_ide_avrdude()
        if f: self.var_avrdude.set(f); self.apply_io_win_config(); messagebox.showinfo("Tìm thấy", f"Đã trỏ tới:\n{f}", parent=self.win_io)
        else: messagebox.showinfo("Không tìm thấy", "Bấm '...' để chọn avrdude.exe từ thư mục cài Arduino IDE.", parent=self.win_io)

    def _browse_avrdude(self):
        p = filedialog.askopenfilename(
            title="Chọn avrdude (avrdude.exe)",
            filetypes=[("avrdude", "avrdude.exe"), ("avrdude", "avrdude"), ("EXE", "*.exe"), ("All", "*.*")],
            parent=self.win_io,
        )
        if p:
            self.var_avrdude.set(p)
            self.apply_io_win_config()

    def _set_zoom(self, val): self.zoom = max(0.7, min(1.4, round(val,2))); self.redraw_canvas(); self._update_status_bar()
    def _push_undo(self):
        self.undo_stack.append(self.project.to_json())
        if len(self.undo_stack) > 60: self.undo_stack.pop(0)
        self.redo_stack.clear()

    def undo(self):
        if self.sim_running: self.stop_simulation()
        if not self.undo_stack: return
        self.redo_stack.append(self.project.to_json()); self.project = PLCProject.from_json(self.undo_stack.pop())
        self.selected_cells.clear(); self.selected_vwires.clear(); self._sync_all_windows(); self.refresh_all()

    def redo(self):
        if self.sim_running: self.stop_simulation()
        if not self.redo_stack: return
        self.undo_stack.append(self.project.to_json()); self.project = PLCProject.from_json(self.redo_stack.pop())
        self.selected_cells.clear(); self.selected_vwires.clear(); self._sync_all_windows(); self.refresh_all()

    def copy_selected(self):
        if not self.selected_cells: return
        mr, mc, fi = min(r for _,r,_ in self.selected_cells), min(c for _,_,c in self.selected_cells), min(i for i,_,_ in self.selected_cells)
        self.clipboard_cells = [(r-mr, c-mc, copy.deepcopy(self.project.rungs[i].cells[r][c])) for i,r,c in self.selected_cells if i==fi]
        self.lbl_status_right.configure(text=f"📋 Đã chép {len(self.clipboard_cells)} ô", fg=THEME["accent"])

    def paste_selected(self):
        if self.sim_running or not self.clipboard_cells: return
        idx, br, bc = min(self.selected_cells) if self.selected_cells else (0,0,0)
        if idx >= len(self.project.rungs): return
        rg = self.project.rungs[idx]; self._push_undo(); ns = set()
        for dr, dc, cc in self.clipboard_cells:
            if 0<=br+dr<rg.rows and 0<=bc+dc<rg.cols: rg.cells[br+dr][bc+dc] = copy.deepcopy(cc); ns.add((idx,br+dr,bc+dc))
        self.selected_cells = ns; self.refresh_all()

    def auto_wire_to_end(self):
        if self.sim_running or not self.selected_cells: return
        idx, r, c = min(self.selected_cells); rg = self.project.rungs[idx]; self._push_undo(); chg = False
        for cc in range(c+1, rg.cols):
            if rg.cells[r][cc].elem_type=="EMPTY": rg.cells[r][cc]=Cell("WIRE"); chg=True
            else: break
        if chg: self.refresh_all()

    def edit_selected_cell(self):
        if self.selected_cells and not self.sim_running: self._edit_cell(*min(self.selected_cells))

    def select_all(self):
        if self.sim_running: self.stop_simulation()
        self.selected_cells = {(i,r,c) for i,rg in enumerate(self.project.rungs) for r in range(rg.rows) for c in range(rg.cols)}
        self.selected_vwires = {(i,r,k) for i,rg in enumerate(self.project.rungs) for r in range(rg.rows-1) for k in range(rg.cols+1) if rg.v_wires[r][k]}
        self.redraw_canvas(); self._update_status_bar()

    def clear_selection(self):
        if self.selected_cells or self.selected_vwires: self.selected_cells.clear(); self.selected_vwires.clear(); self.redraw_canvas(); self._update_status_bar()

    def delete_selected(self):
        if self.sim_running or (not self.selected_cells and not self.selected_vwires): return
        self._push_undo()
        for i,r,c in self.selected_cells:
            if i<len(self.project.rungs): self.project.rungs[i].cells[r][c] = Cell("EMPTY")
        for i,r,k in self.selected_vwires:
            if i<len(self.project.rungs): self.project.rungs[i].v_wires[r][k] = False
        self.selected_cells.clear(); self.selected_vwires.clear(); self.refresh_all()

    def insert_rung(self):
        if self.sim_running: self.stop_simulation()
        self._push_undo(); self.project.rungs.insert((min(i for i,_,_ in self.selected_cells)+1)if self.selected_cells else len(self.project.rungs), Rung(4,8)); self.refresh_all()

    def insert_rung_template(self, kind):
        if self.sim_running: return
        if kind=="latch":
            templates=[copy.deepcopy(PLCProject.create_default().rungs[1])]
        elif kind=="timer":
            first=Rung(3,8,"TON T0 trễ 1 giây khi X0 bật")
            first.cells[0][0]=Cell("NO","X0")
            for c in range(1,7): first.cells[0][c]=Cell("WIRE")
            first.cells[0][7]=Cell("TON","T0",1000)
            second=Rung(3,8,"T0 hết thời gian → bật Y0")
            second.cells[0][0]=Cell("NO","T0")
            for c in range(1,7): second.cells[0][c]=Cell("WIRE")
            second.cells[0][7]=Cell("COIL","Y0")
            templates=[first,second]
        else: return
        pos=min(i for i,_,_ in self.selected_cells)+1 if self.selected_cells else len(self.project.rungs)
        self._push_undo(); self.project.rungs[pos:pos]=templates
        self.selected_cells={(pos,0,0)}; self.selected_vwires.clear(); self._select_tool("SELECT"); self.refresh_all()

    def _popup_rung_templates(self):
        menu=tk.Menu(self.root,tearoff=0)
        menu.add_command(label="Start / Stop tự giữ",command=lambda:self.insert_rung_template("latch"))
        menu.add_command(label="Timer trễ → cuộn dây",command=lambda:self.insert_rung_template("timer"))
        try: menu.tk_popup(self.root.winfo_pointerx(),self.root.winfo_pointery())
        finally: menu.grab_release()

    def _navigate_ladder(self, dx, dy):
        if self.sim_running or not self.project.rungs: return
        if self.selected_cells:
            idx,r,c=min(self.selected_cells)
        else: idx,r,c=0,0,0
        rung=self.project.rungs[idx]; r=max(0,min(rung.rows-1,r+dy)); c=max(0,min(rung.cols-1,c+dx))
        self.selected_cells={(idx,r,c)}; self.selected_vwires.clear(); self.redraw_canvas(); self._update_status_bar()

    def toggle_selected_contact(self):
        if self.sim_running or len(self.selected_cells)!=1: return
        idx,r,c=next(iter(self.selected_cells)); cell=self.project.rungs[idx].cells[r][c]
        if cell.elem_type not in ("NO","NC"): return
        self._push_undo(); cell.elem_type="NC" if cell.elem_type=="NO" else "NO"; self.refresh_all()

    def delete_current_rung(self):
        if self.sim_running or len(self.project.rungs)<=1: return
        self._push_undo(); pos=max(0,min(min(i for i,_,_ in self.selected_cells)if self.selected_cells else len(self.project.rungs)-1,len(self.project.rungs)-1))
        self.project.rungs.pop(pos); self.selected_cells.clear(); self.selected_vwires.clear(); self.refresh_all()

    def move_rung(self, d):
        if self.sim_running or not self.selected_cells: return
        idx = min(i for i,_,_ in self.selected_cells); ni = idx+d
        if 0<=ni<len(self.project.rungs):
            self._push_undo(); self.project.rungs[idx],self.project.rungs[ni]=self.project.rungs[ni],self.project.rungs[idx]
            self.selected_cells={(ni,r,c) for i,r,c in self.selected_cells if i==idx}; self.refresh_all()

    def resize_rung(self, dr, dc):
        if self.sim_running: return
        idx = min(i for i,_,_ in self.selected_cells) if self.selected_cells else 0
        rg = self.project.rungs[idx]; nr, nc = max(2,min(10,rg.rows+dr)), max(4,min(14,rg.cols+dc))
        if nr==rg.rows and nc==rg.cols: return
        self._push_undo()
        rg.cells = [[rg.cells[r][c] if(r<rg.rows and c<rg.cols)else Cell() for c in range(nc)] for r in range(nr)]
        rg.v_wires = [[rg.v_wires[r][k] if(r<rg.rows-1 and k<rg.cols+1)else False for k in range(nc+1)] for r in range(nr-1)]
        rg.rows, rg.cols = nr, nc; self.refresh_all()

    # --- HMI Events (chi chay khi win_hmi dang mo) ---
    def _on_hmi_stage_resize(self, e):
        prof = TFT_PROFILES.get(self.project.hmi.driver, TFT_PROFILES["ILI9341 (320x240)"])
        ns = max(0.45, min(2.2, min(max(100,e.width-60)/prof["w"], max(80,e.height-70)/prof["h"])))
        if abs(ns - self.hmi_scale) > 0.015: self.hmi_scale = ns; self._redraw_hmi_tft()

    def _recalc_hmi_scale(self):
        if not self._alive(self.win_hmi): return
        w, h = self.hmi_stage.winfo_width(), self.hmi_stage.winfo_height()
        if w > 40 and h > 40:
            prof = TFT_PROFILES.get(self.project.hmi.driver, TFT_PROFILES["ILI9341 (320x240)"])
            self.hmi_scale = max(0.45, min(2.2, min((w-60)/prof["w"], (h-70)/prof["h"])))

    def _sync_hmi_ui_from_project(self):
        if not self._alive(self.win_hmi): return
        h = self.project.hmi
        self.v_hmi_en.set(h.enabled); self.v_hmi_drv.set(h.driver)
        self.v_tft_cs.set(h.pin_cs); self.v_tft_dc.set(h.pin_dc); self.v_tft_rst.set(h.pin_rst)
        self.v_btn_up.set(h.btn_up); self.v_btn_down.set(h.btn_down); self.v_btn_ok.set(h.btn_ok); self.v_btn_back.set(h.btn_back)
        if not h.pages: h.pages = [HmiPage("Trang 1","#0f172a",[])]
        names = [f"{i+1}. {p.name}" for i,p in enumerate(h.pages)]; self.cb_hmi_page.configure(values=names)
        self.hmi_design_page = max(0, min(self.hmi_design_page, len(h.pages)-1))
        self.v_hmi_page_sel.set(names[self.hmi_design_page]); self._recalc_hmi_scale(); self._sync_hmi_listbox(); self._redraw_hmi_tft()

    def _sync_hmi_listbox(self):
        if not self._alive(self.win_hmi): return
        self.hmi_list.delete(0, tk.END); ws = self.project.hmi.pages[self.hmi_design_page].widgets; n = len(ws)
        for wi in range(n-1, -1, -1):
            w = ws[wi]; self.hmi_list.insert(tk.END, f"[{wi+1}] {w.wtype:<6} {w.var or w.text[:8] or f'{w.w}x{w.h}'}")
        if self.hmi_selected_idx is not None and 0<=self.hmi_selected_idx<n:
            li = n-1-self.hmi_selected_idx; self.hmi_list.selection_set(li); self.hmi_list.see(li)
        self._update_hmi_coord_label()

    def _update_hmi_coord_label(self):
        if not self._alive(self.win_hmi): return
        ws = self.project.hmi.pages[self.hmi_design_page].widgets
        if self.hmi_selected_idx is not None and 0<=self.hmi_selected_idx<len(ws):
            w = ws[self.hmi_selected_idx]; self.lbl_hmi_coords.configure(text=f"{w.wtype} • X:{w.x} Y:{w.y} • W:{w.w} H:{w.h}")
        else:
            p=TFT_PROFILES.get(self.project.hmi.driver,TFT_PROFILES["ILI9341 (320x240)"]); pg=self.project.hmi.pages[self.hmi_design_page]
            self.lbl_hmi_coords.configure(text=f"{p['w']}×{p['h']} px • {len(pg.widgets)} widget • Chọn widget để sửa")

    def _on_hmi_list_select(self, _=None):
        s = self.hmi_list.curselection(); ws = self.project.hmi.pages[self.hmi_design_page].widgets
        if s and ws: self.hmi_selected_idx = len(ws)-1-int(s[0]); self._update_hmi_coord_label(); self._redraw_hmi_tft()

    def _on_hmi_setting_change(self):
        if not self._alive(self.win_hmi): return
        self._push_undo(); h = self.project.hmi
        h.enabled, h.driver = self.v_hmi_en.get(), self.v_hmi_drv.get()
        h.pin_cs, h.pin_dc, h.pin_rst = self.v_tft_cs.get().strip() or "10", self.v_tft_dc.get().strip() or "9", self.v_tft_rst.get().strip() or "8"
        h.btn_up, h.btn_down, h.btn_ok, h.btn_back = self.v_btn_up.get().strip() or "6", self.v_btn_down.get().strip() or "7", self.v_btn_ok.get().strip() or "A1", self.v_btn_back.get().strip() or "A2"
        self._recalc_hmi_scale(); self.refresh_all()
        if self._alive(getattr(self, "win_wiring", None)): self._draw_wiring_diagram()

    def _on_hmi_page_select(self, _=None):
        if self.cb_hmi_page.current() >= 0: self.hmi_design_page, self.hmi_selected_idx = self.cb_hmi_page.current(), None; self._sync_hmi_listbox(); self._redraw_hmi_tft()

    def _rename_hmi_page(self):
        pg = self.project.hmi.pages[self.hmi_design_page]; nn = simpledialog.askstring("Đổi tên trang", "Tên mới:", initialvalue=pg.name, parent=self.win_hmi)
        if nn and nn.strip(): self._push_undo(); pg.name = nn.strip(); self._sync_hmi_ui_from_project(); self.refresh_all()

    def _pick_hmi_page_bg(self):
        if self.sim_running: return
        pg = self.project.hmi.pages[self.hmi_design_page]; _, hc = colorchooser.askcolor(color=pg.bg_color, parent=self.win_hmi)
        if hc: self._push_undo(); pg.bg_color = hc; self.refresh_all()

    def _add_hmi_page(self):
        self._push_undo(); n = len(self.project.hmi.pages)+1
        self.project.hmi.pages.append(HmiPage(f"Trang {n}","#0f172a",[HmiWidget("LABEL",10,8,text=f"TRANG {n}",fg_color="#38bdf8",bold=True,icon="HOME"),HmiWidget("BTN",12,165,w=130,h=28,text="TRANG 1",action="GOTO_PAGE",target_page=0,align="CENTER",icon="LEFT")]))
        self.hmi_design_page, self.hmi_selected_idx = len(self.project.hmi.pages)-1, None; self._sync_hmi_ui_from_project(); self.refresh_all()

    def _duplicate_hmi_page(self):
        if self.sim_running: return
        old=self.project.hmi.pages[self.hmi_design_page]; self._push_undo(); new=copy.deepcopy(old); new.name=f"{old.name} (Bản sao)"
        self.project.hmi.pages.append(new); self.hmi_design_page=len(self.project.hmi.pages)-1; self.hmi_selected_idx=None; self._sync_hmi_ui_from_project(); self.refresh_all()

    def _apply_hmi_template(self):
        if self.sim_running: messagebox.showinfo("Đang mô phỏng","Dừng mô phỏng trước khi áp dụng mẫu.",parent=self.win_hmi); return
        pg=self.project.hmi.pages[self.hmi_design_page]
        if pg.widgets and not messagebox.askyesno("Thay giao diện?",f"Mẫu sẽ thay các widget trên trang '{pg.name}'. Tiếp tục?",parent=self.win_hmi): return
        name=self.v_hmi_template.get()
        if name=="Điều khiển bơm":
            bg="#081827"; ws=[HmiWidget("RECT",0,0,w=320,h=34,fg_color="#164e63",bg_color="#0e2938"),HmiWidget("LABEL",10,8,text="PUMP STATION",fg_color="#67e8f9",bold=True,icon="PUMP"),HmiWidget("SWITCH_TEXT",10,47,w=132,h=25,text="PUMP RUN",text_off="PUMP STOP",var="M0",fg_color="#22c55e",bg_color="#475569",bold=True,align="CENTER"),HmiWidget("LAMP",167,49,text="PUMP Y0",var="Y0",fg_color="#4ade80",bg_color="#475569"),HmiWidget("NUM_DISP",10,82,w=142,h=27,text="Pressure",var="D0",unit="bar",fg_color="#fbbf24",bg_color="#102a3a",bold=True),HmiWidget("BAR",10,120,w=195,h=22,text="Flow",var="AI0",min_val=0,max_val=1023,fg_color="#22d3ee",bg_color="#102a3a"),HmiWidget("BTN",10,171,w=130,h=34,text="START",var="M0",bg_color="#0891b2",bold=True,align="CENTER",icon="PLAY"),HmiWidget("BTN",155,171,w=130,h=34,text="STOP",var="M1",bg_color="#e11d48",bold=True,align="CENTER",icon="STOP")]
        elif name=="Giám sát nhiệt độ":
            bg="#111827"; ws=[HmiWidget("RECT",0,0,w=320,h=34,fg_color="#312e81",bg_color="#1e1b4b"),HmiWidget("LABEL",10,8,text="PROCESS TEMPERATURE",fg_color="#c4b5fd",bold=True,icon="TEMP"),HmiWidget("NUM_DISP",12,48,w=165,h=32,text="Temp",var="AI0",unit="C",fg_color="#fde68a",bg_color="#1f2937",bold=True,font_size=2),HmiWidget("GAUGE",205,45,w=98,h=82,var="AI0",min_val=0,max_val=1023,fg_color="#a78bfa",bg_color="#1f2937"),HmiWidget("CHART",12,94,w=184,h=75,text="Trend",var="AI0",min_val=0,max_val=1023,fg_color="#22d3ee",bg_color="#0b1220"),HmiWidget("LAMP",12,180,text="ALARM",var="M0",fg_color="#fb7185",bg_color="#475569"),HmiWidget("SWITCH_TEXT",130,177,w=165,h=27,text="SYSTEM ON",text_off="SYSTEM OFF",var="M1",fg_color="#34d399",bg_color="#475569",bold=True,align="CENTER")]
        else:
            bg="#0b1220"; ws=[HmiWidget("RECT",0,0,w=320,h=34,fg_color="#1e3a8a",bg_color="#172554"),HmiWidget("LABEL",10,8,text="DASHBOARD",fg_color="#93c5fd",bold=True,icon="BOLT"),HmiWidget("SWITCH_TEXT",10,46,w=132,h=24,text="SYSTEM ON",text_off="SYSTEM OFF",var="M0",fg_color="#34d399",bg_color="#ef4444",bold=True,align="CENTER"),HmiWidget("LAMP",164,48,text="OUTPUT Y1",var="Y1",fg_color="#4ade80",bg_color="#475569"),HmiWidget("NUM_DISP",10,82,w=145,h=27,text="Value D0",var="D0",fg_color="#facc15",bg_color="#172033",bold=True),HmiWidget("GAUGE",204,72,w=96,h=80,var="AI0",min_val=0,max_val=1023,fg_color="#38bdf8",bg_color="#172033"),HmiWidget("BAR",10,120,w=176,h=20,text="AI0",var="AI0",min_val=0,max_val=1023,fg_color="#34d399",bg_color="#172033"),HmiWidget("BTN",10,174,w=132,h=34,text="CONTROL",var="M0",bg_color="#2563eb",bold=True,align="CENTER",icon="PLAY"),HmiWidget("CHART",158,164,w=144,h=48,text="Trend AI0",var="AI0",min_val=0,max_val=1023,fg_color="#22d3ee",bg_color="#020617")]
        prof=TFT_PROFILES.get(self.project.hmi.driver,TFT_PROFILES["ILI9341 (320x240)"]); sx=prof["w"]/320; sy=prof["h"]/240
        for widget in ws: widget.x=int(widget.x*sx); widget.y=int(widget.y*sy); widget.w=max(16,int(widget.w*sx)); widget.h=max(12,int(widget.h*sy))
        self._push_undo(); pg.bg_color=bg; pg.widgets=ws; self.hmi_selected_idx=None; self._sync_hmi_listbox(); self.refresh_all()

    def _center_hmi_widget(self, axis):
        if self.hmi_selected_idx is None: return
        ws=self.project.hmi.pages[self.hmi_design_page].widgets
        if not 0<=self.hmi_selected_idx<len(ws): return
        w=ws[self.hmi_selected_idx]; x1,y1,x2,y2=self._wbbox(w); p=TFT_PROFILES.get(self.project.hmi.driver,TFT_PROFILES["ILI9341 (320x240)"]); self._push_undo()
        if axis=="x": w.x=max(0,(p["w"]-(x2-x1))//2//4*4)
        else: w.y=max(0,(p["h"]-(y2-y1))//2//4*4)
        self._sync_hmi_listbox(); self.refresh_all()

    def _show_hmi_context_menu(self,e):
        if self.sim_running: return
        s=max(0.2,self.hmi_scale); x,y=e.x/s,e.y/s; ws=self.project.hmi.pages[self.hmi_design_page].widgets
        hit=next((i for i in range(len(ws)-1,-1,-1) if self._wbbox(ws[i])[0]<=x<=self._wbbox(ws[i])[2] and self._wbbox(ws[i])[1]<=y<=self._wbbox(ws[i])[3]),None)
        if hit is not None: self.hmi_selected_idx=hit; self._sync_hmi_listbox(); self._redraw_hmi_tft()
        m=tk.Menu(self.win_hmi,tearoff=0)
        m.add_command(label="Sửa thuộc tính…",command=lambda:self._on_hmi_canvas_dblclick(None),state=tk.NORMAL if hit is not None else tk.DISABLED)
        m.add_command(label="Nhân bản widget (Ctrl+D)",command=self._dup_hmi_widget,state=tk.NORMAL if hit is not None else tk.DISABLED)
        m.add_separator(); m.add_command(label="Căn giữa ngang",command=lambda:self._center_hmi_widget("x"),state=tk.NORMAL if hit is not None else tk.DISABLED)
        m.add_command(label="Căn giữa dọc",command=lambda:self._center_hmi_widget("y"),state=tk.NORMAL if hit is not None else tk.DISABLED)
        m.add_separator(); m.add_command(label="Xóa widget (Del)",command=self._del_hmi_widget,state=tk.NORMAL if hit is not None else tk.DISABLED)
        try: m.tk_popup(e.x_root,e.y_root)
        finally: m.grab_release()

    def _del_hmi_page(self):
        if len(self.project.hmi.pages)<=1: return
        self._push_undo(); self.project.hmi.pages.pop(self.hmi_design_page); self.hmi_design_page, self.hmi_selected_idx = max(0,self.hmi_design_page-1), None
        self._sync_hmi_ui_from_project(); self.refresh_all()

    def _move_hmi_z(self, d):
        if self.sim_running or self.hmi_selected_idx is None: return
        ws = self.project.hmi.pages[self.hmi_design_page].widgets; i, ni = self.hmi_selected_idx, self.hmi_selected_idx+d
        if 0<=i<len(ws) and 0<=ni<len(ws): self._push_undo(); ws[i],ws[ni]=ws[ni],ws[i]; self.hmi_selected_idx=ni; self._sync_hmi_listbox(); self.refresh_all()

    def _dup_hmi_widget(self):
        if self.sim_running or self.hmi_selected_idx is None: return
        ws = self.project.hmi.pages[self.hmi_design_page].widgets
        if 0<=self.hmi_selected_idx<len(ws):
            prof=TFT_PROFILES.get(self.project.hmi.driver,TFT_PROFILES["ILI9341 (320x240)"])
            self._push_undo(); nw=copy.deepcopy(ws[self.hmi_selected_idx]); nw.x=min(prof["w"]-20,nw.x+12); nw.y=min(prof["h"]-16,nw.y+12)
            ws.append(nw); self.hmi_selected_idx=len(ws)-1; self._sync_hmi_listbox(); self.refresh_all()

    def _add_selected_hmi_widget(self):
        if self.sim_running: self.stop_simulation()
        wt = self._hmi_add_map.get(self.cb_hmi_add.get(), "BTN")
        defs = {"LABEL":HmiWidget("LABEL",12,32,text="TIEU DE",fg_color="#38bdf8",bold=True),"LAMP":HmiWidget("LAMP",12,60,text="Den Y0",var="Y0",fg_color="#22c55e",bg_color="#64748b"),
                "NUM_DISP":HmiWidget("NUM_DISP",12,90,w=155,h=22,text="Gia tri",var="D0",fg_color="#facc15"),"NUM_EDIT":HmiWidget("NUM_EDIT",12,120,w=200,h=26,text="Chinh D0",var="D0",fg_color="#38bdf8",bold=True),
                "BTN":HmiWidget("BTN",12,160,w=130,h=28,text="NUT M0",var="M0",bg_color="#2563eb",bold=True,align="CENTER",icon="PLAY"),"BAR":HmiWidget("BAR",12,100,w=160,h=22,var="AI0",fg_color="#10b981"),
                "GAUGE":HmiWidget("GAUGE",190,60,w=96,h=68,var="AI0",fg_color="#38bdf8"),"CHART":HmiWidget("CHART",12,70,w=260,h=76,var="AI0",fg_color="#22c55e",bg_color="#020617"),
                "SWITCH_TEXT":HmiWidget("SWITCH_TEXT",12,40,w=130,h=22,text="CHAY",text_off="DUNG",var="M0",fg_color="#22c55e",bg_color="#ef4444",bold=True,align="CENTER"),
                "ICON":HmiWidget("ICON",250,40,var="M0",fg_color="#22c55e",bg_color="#64748b",icon="MOTOR"),"RECT":HmiWidget("RECT",0,0,w=320,h=28,fg_color="#334155")}
        dlg = HmiWidgetDialog(self.win_hmi, defs[wt], len(self.project.hmi.pages))
        if dlg.result: self._push_undo(); pg=self.project.hmi.pages[self.hmi_design_page]; pg.widgets.append(dlg.result); self.hmi_selected_idx=len(pg.widgets)-1; self._sync_hmi_listbox(); self.refresh_all()

    def _del_hmi_widget(self):
        if self.sim_running or self.hmi_selected_idx is None: return
        pg = self.project.hmi.pages[self.hmi_design_page]
        if 0<=self.hmi_selected_idx<len(pg.widgets): self._push_undo(); pg.widgets.pop(self.hmi_selected_idx); self.hmi_selected_idx=None; self._sync_hmi_listbox(); self.refresh_all()

    def _wbbox(self, w):
        if w.wtype=="LABEL": return (w.x,w.y,w.x+max(70,len(w.text)*(7*w.font_size)+(24 if w.icon!="NONE"else 8)),w.y+max(18,14*w.font_size))
        if w.wtype=="LAMP": return (w.x,w.y,w.x+max(100,len(w.text)*7+26),w.y+20)
        if w.wtype=="ICON": return (w.x,w.y,w.x+18,w.y+18)
        if w.wtype=="GAUGE": return (w.x,w.y,w.x+max(64,w.w),w.y+max(52,w.h))
        return (w.x,w.y,w.x+w.w,w.y+w.h)

    def _is_resizable(self, w): return w.wtype in ("RECT","BTN","BAR","CHART","GAUGE","SWITCH_TEXT","NUM_DISP","NUM_EDIT")

    def _on_hmi_canvas_motion(self, e):
        if self.sim_running or self.hmi_drag_mode: return
        s = max(0.2,self.hmi_scale); lx,ly = e.x/s,e.y/s; ws = self.project.hmi.pages[self.hmi_design_page].widgets; cur = ""
        if self.hmi_selected_idx is not None and 0<=self.hmi_selected_idx<len(ws):
            w=ws[self.hmi_selected_idx]; x1,y1,x2,y2=self._wbbox(w)
            if self._is_resizable(w) and abs(lx-x2)<=7/s and abs(ly-y2)<=7/s: cur="sizing"
            elif x1<=lx<=x2 and y1<=ly<=y2: cur="fleur"
        try: self.hmi_canvas.configure(cursor=cur)
        except tk.TclError: pass

    def _on_hmi_canvas_press(self, e):
        if self.sim_running: return
        s = max(0.2,self.hmi_scale); lx,ly = e.x/s,e.y/s; ws = self.project.hmi.pages[self.hmi_design_page].widgets
        if self.hmi_selected_idx is not None and 0<=self.hmi_selected_idx<len(ws):
            w=ws[self.hmi_selected_idx]; x1,y1,x2,y2=self._wbbox(w)
            if self._is_resizable(w) and abs(lx-x2)<=7/s and abs(ly-y2)<=7/s: self._push_undo(); self.hmi_drag_mode,self.hmi_drag_offset="RESIZE",(lx,ly); return
        hit = None
        for i in range(len(ws)-1,-1,-1):
            x1,y1,x2,y2 = self._wbbox(ws[i])
            if x1<=lx<=x2 and y1<=ly<=y2: hit=i; break
        self.hmi_selected_idx = hit
        if hit is not None: self._push_undo(); self.hmi_drag_mode,self.hmi_drag_offset="MOVE",(lx-ws[hit].x,ly-ws[hit].y)
        else: self.hmi_drag_mode,self.hmi_drag_offset=None,None
        self._sync_hmi_listbox(); self._redraw_hmi_tft()

    def _on_hmi_canvas_drag(self, e):
        if self.sim_running or self.hmi_selected_idx is None or not self.hmi_drag_mode: return
        s=max(0.2,self.hmi_scale); lx,ly=e.x/s,e.y/s; w=self.project.hmi.pages[self.hmi_design_page].widgets[self.hmi_selected_idx]
        prof=TFT_PROFILES.get(self.project.hmi.driver,TFT_PROFILES["ILI9341 (320x240)"])
        if self.hmi_drag_mode=="RESIZE":
            mw,mh=(64,52)if w.wtype=="GAUGE"else(24,14)
            w.w=max(mw,min(prof["w"]-w.x,int(round((lx-w.x)/4.0)*4))); w.h=max(mh,min(prof["h"]-w.y,int(round((ly-w.y)/4.0)*4)))
        else:
            x1,y1,x2,y2=self._wbbox(w); bw,bh=max(16,x2-x1),max(12,y2-y1)
            w.x=max(0,min(max(0,prof["w"]-bw),int(round((lx-self.hmi_drag_offset[0])/4.0)*4)))
            w.y=max(0,min(max(0,prof["h"]-bh),int(round((ly-self.hmi_drag_offset[1])/4.0)*4)))
        self._update_hmi_coord_label(); self._redraw_hmi_tft()

    def _on_hmi_canvas_release(self, _):
        if not self.sim_running and self.hmi_drag_mode: self.hmi_drag_mode,self.hmi_drag_offset=None,None; self._sync_hmi_listbox(); self.refresh_all()

    def _on_hmi_canvas_dblclick(self, _):
        if self.sim_running or self.hmi_selected_idx is None: return
        pg=self.project.hmi.pages[self.hmi_design_page]
        if 0<=self.hmi_selected_idx<len(pg.widgets):
            dlg=HmiWidgetDialog(self.win_hmi,pg.widgets[self.hmi_selected_idx],len(self.project.hmi.pages))
            if dlg.result: self._push_undo(); pg.widgets[self.hmi_selected_idx]=dlg.result; self._sync_hmi_listbox(); self.refresh_all()

    def _on_hmi_hw_key(self, key):
        if not self.sim_running: messagebox.showinfo("Chưa mô phỏng","Nhấn '▶ Mô phỏng' để bấm 4 nút TFT.",parent=self.win_hmi); return
        self.simulator.hmi_press_key(key, self.project); self._redraw_hmi_tft()

    def _draw_tk_icon(self, icon, x, y, col, s=1.0):
        c=self.hmi_canvas; sx=lambda v:x+v*s; sy=lambda v:y+v*s; lw=max(1,int(round(2*s)))
        if icon=="POWER": c.create_oval(sx(3),sy(4),sx(13),sy(14),outline=col,width=lw); c.create_line(sx(8),sy(2),sx(8),sy(8),fill=col,width=lw)
        elif icon=="PLAY": c.create_polygon(sx(3),sy(2),sx(3),sy(14),sx(14),sy(8),fill=col)
        elif icon=="STOP": c.create_rectangle(sx(3),sy(3),sx(13),sy(13),fill=col,outline="")
        elif icon=="PAUSE": c.create_rectangle(sx(3),sy(2),sx(7),sy(14),fill=col,outline=""); c.create_rectangle(sx(9),sy(2),sx(13),sy(14),fill=col,outline="")
        elif icon=="SETTINGS": c.create_oval(sx(5),sy(5),sx(11),sy(11),outline=col,width=lw); c.create_oval(sx(2),sy(2),sx(14),sy(14),outline=col,width=1)
        elif icon=="MOTOR": c.create_oval(sx(1),sy(1),sx(15),sy(15),outline=col,width=lw); c.create_text(sx(8),sy(8),text="M",fill=col,font=("Consolas",max(6,int(8*s)),"bold"))
        elif icon=="PUMP": c.create_oval(sx(2),sy(2),sx(14),sy(14),outline=col,width=lw); c.create_polygon(sx(6),sy(4),sx(13),sy(8),sx(6),sy(12),fill=col)
        elif icon=="TEMP": c.create_rectangle(sx(6),sy(2),sx(10),sy(11),outline=col); c.create_oval(sx(5),sy(9),sx(11),sy(15),fill=col,outline="")
        elif icon=="WARN": c.create_polygon(sx(8),sy(2),sx(2),sy(14),sx(14),sy(14),outline=col,fill="",width=lw); c.create_line(sx(8),sy(6),sx(8),sy(10),fill=col,width=lw)
        elif icon=="BOLT": c.create_polygon(sx(9),sy(1),sx(3),sy(9),sx(9),sy(9),fill=col); c.create_polygon(sx(7),sy(7),sx(13),sy(7),sx(7),sy(15),fill=col)
        elif icon=="UP": c.create_polygon(sx(8),sy(3),sx(2),sy(13),sx(14),sy(13),fill=col)
        elif icon=="DOWN": c.create_polygon(sx(2),sy(3),sx(14),sy(3),sx(8),sy(13),fill=col)
        elif icon=="LEFT": c.create_polygon(sx(3),sy(8),sx(13),sy(2),sx(13),sy(14),fill=col)
        elif icon=="RIGHT": c.create_polygon(sx(13),sy(8),sx(3),sy(2),sx(3),sy(14),fill=col)
        elif icon=="HOME": c.create_polygon(sx(8),sy(2),sx(2),sy(8),sx(14),sy(8),outline=col,fill="",width=lw); c.create_rectangle(sx(4),sy(8),sx(12),sy(14),outline=col)
        elif icon=="CHECK": c.create_line(sx(2),sy(8),sx(6),sy(13),sx(14),sy(3),fill=col,width=lw)

    def _redraw_hmi_tft(self):
        if not self._alive(self.win_hmi): return
        prof=TFT_PROFILES.get(self.project.hmi.driver,TFT_PROFILES["ILI9341 (320x240)"]); s=max(0.2,self.hmi_scale)
        cw,ch=max(80,int(round(prof["w"]*s))),max(64,int(round(prof["h"]*s)))
        self.hmi_canvas.configure(width=cw,height=ch); self.hmi_canvas.delete("all")
        pages=self.project.hmi.pages
        if not pages: return
        live=(self.sim_running or self.online_running)
        pi=max(0,min(self.simulator.hmi_page if live else self.hmi_design_page,len(pages)-1)); pg=pages[pi]; self.hmi_canvas.configure(bg=pg.bg_color)
        if not live and getattr(self,"v_hmi_grid",None) is not None and self.v_hmi_grid.get():
            try:
                hx=pg.bg_color.lstrip("#"); rr,gg,bb=int(hx[:2],16),int(hx[2:4],16),int(hx[4:6],16); gc="#cbd5e1" if (0.2126*rr+0.7152*gg+0.0722*bb)>145 else "#334155"
            except (ValueError,IndexError): gc="#334155"
            for gx in range(16,prof["w"],16): self.hmi_canvas.create_line(gx*s,0,gx*s,ch,fill=gc,dash=(1,8))
            for gy in range(16,prof["h"],16): self.hmi_canvas.create_line(0,gy*s,cw,gy*s,fill=gc,dash=(1,8))
        icnt=sum(1 for w in pg.widgets if w.wtype in("NUM_EDIT","BTN")); ccur=(self.simulator.hmi_cursor%icnt)if(live and icnt>0)else -1; ii=0
        for idx,w in enumerate(pg.widgets):
            pt=max(6,int(round({1:9,2:13,3:17}.get(int(w.font_size),9)*s))); st=" ".join([v for v in("bold"if w.bold else"","italic"if w.italic else"")if v])
            fnt=("Consolas",pt,st)if st else("Consolas",pt); txo=20*s if w.icon!="NONE"else 0; wx,wy,ww,wh=w.x*s,w.y*s,w.w*s,w.h*s
            if w.wtype=="RECT": self.hmi_canvas.create_rectangle(wx,wy,wx+ww,wy+wh,fill=w.bg_color,outline=w.fg_color)
            elif w.wtype=="LABEL":
                if w.icon!="NONE": self._draw_tk_icon(w.icon,wx,wy,w.fg_color,s)
                self.hmi_canvas.create_text(wx+txo,wy+2*s,text=w.text,anchor="nw",fill=w.fg_color,font=fnt)
            elif w.wtype=="ICON":
                on=(not live)or(not w.var.strip())or self.simulator._get_contact(w.var); self._draw_tk_icon(w.icon if w.icon!="NONE"else"BOLT",wx,wy,w.fg_color if on else w.bg_color,s)
            elif w.wtype=="LAMP":
                on=live and self.simulator._get_contact(w.var); self.hmi_canvas.create_oval(wx+s,wy+2*s,wx+15*s,wy+16*s,fill=w.fg_color if on else w.bg_color,outline="#fff"); self.hmi_canvas.create_text(wx+20*s,wy+9*s,text=w.text,anchor="w",fill="#fff",font=fnt)
            elif w.wtype=="SWITCH_TEXT":
                on=live and self.simulator._get_contact(w.var); self.hmi_canvas.create_rectangle(wx,wy,wx+ww,wy+wh,fill=w.fg_color if on else w.bg_color,outline="#fff")
                ax=wx+(ww/2 if w.align=="CENTER"else(ww-6*s if w.align=="RIGHT"else 6*s)); self.hmi_canvas.create_text(ax,wy+wh/2,text=w.text if on else w.text_off,anchor="center"if w.align=="CENTER"else("e"if w.align=="RIGHT"else"w"),fill="#000",font=fnt)
            elif w.wtype=="NUM_DISP":
                val=self.simulator.hmi_get_value(w.var)if live else 0; self.hmi_canvas.create_rectangle(wx,wy,wx+ww,wy+wh,fill=w.bg_color,outline="#334155"); self.hmi_canvas.create_text(wx+5*s,wy+wh/2,text=f"{w.text}: {val} {w.unit}".strip(),anchor="w",fill=w.fg_color,font=fnt)
            elif w.wtype=="NUM_EDIT":
                foc=(live and ii==ccur); ed=(foc and self.simulator.hmi_editing); val=self.simulator.hmi_get_value(w.var)if live else 0
                self.hmi_canvas.create_rectangle(wx,wy,wx+ww,wy+wh,fill=w.bg_color,outline="#ef4444"if ed else("#facc15"if foc else"#64748b"),width=2 if foc else 1)
                self.hmi_canvas.create_text(wx+6*s,wy+wh/2,text=f"{'* 'if ed else('> 'if foc else'')}{w.text}: {val} {w.unit}".strip(),anchor="w",fill=w.fg_color,font=fnt); ii+=1
            elif w.wtype=="BAR":
                val=self.simulator.hmi_get_value(w.var)if live else(w.min_val+w.max_val)//2; sp=max(1,w.max_val-w.min_val); fw=int((max(w.min_val,min(w.max_val,val))-w.min_val)*(ww-4*s)/sp)
                self.hmi_canvas.create_rectangle(wx,wy,wx+ww,wy+wh,fill=w.bg_color,outline="#fff")
                if fw>0: self.hmi_canvas.create_rectangle(wx+2*s,wy+2*s,wx+2*s+fw,wy+wh-2*s,fill=w.fg_color,outline="")
            elif w.wtype=="GAUGE":
                gw,gh=max(64*s,ww),max(52*s,wh); val=self.simulator.hmi_get_value(w.var)if live else(w.min_val+w.max_val)//2; sp=max(1,w.max_val-w.min_val)
                ang=math.pi-((max(w.min_val,min(w.max_val,val))-w.min_val)/sp)*math.pi; cx,cy=wx+gw/2,wy+gh*0.65; rad=max(12*s,min(gw/2-6*s,gh*0.52)); nl=max(8*s,rad-5*s)
                self.hmi_canvas.create_rectangle(wx,wy,wx+gw,wy+gh,fill=w.bg_color,outline="#64748b"); self.hmi_canvas.create_arc(cx-rad,cy-rad,cx+rad,cy+rad,start=0,extent=180,style=tk.ARC,outline="#fff",width=max(1,int(2*s)))
                self.hmi_canvas.create_line(cx,cy,cx+nl*math.cos(ang),cy-nl*math.sin(ang),fill=w.fg_color,width=max(1,int(2*s))); self.hmi_canvas.create_oval(cx-3*s,cy-3*s,cx+3*s,cy+3*s,fill="#fff"); self.hmi_canvas.create_text(cx,cy+10*s,text=str(val),fill="#fff",font=("Consolas",max(6,int(8*s)),"bold"))
            elif w.wtype=="CHART":
                ck,pts=f"{pi}_{idx}",max(10,min(50,w.w//6)); buf=self.simulator.charts.setdefault(ck,[w.min_val]*pts)
                if live: buf.append(self.simulator.hmi_get_value(w.var)); buf.pop(0)if len(buf)>pts else None
                self.hmi_canvas.create_rectangle(wx,wy,wx+ww,wy+wh,fill=w.bg_color,outline="#64748b"); sp=max(1,w.max_val-w.min_val)
                coords=[v for bi,bv in enumerate(buf) for v in(wx+2*s+bi*(ww-4*s)/max(1,len(buf)-1),wy+wh-3*s-((max(w.min_val,min(w.max_val,bv))-w.min_val)*(wh-6*s)/sp))]
                if len(coords)>=4: self.hmi_canvas.create_line(*coords,fill=w.fg_color,width=max(1,int(2*s)))
            elif w.wtype=="BTN":
                foc=(live and ii==ccur); act=(live and w.action!="GOTO_PAGE"and self.simulator._get_contact(w.var)); bg,fg=("#22c55e","#000")if act else(w.bg_color,w.fg_color)
                self.hmi_canvas.create_rectangle(wx,wy,wx+ww,wy+wh,fill=bg,outline="#facc15"if foc else"#fff",width=2 if foc else 1)
                if w.icon!="NONE": self._draw_tk_icon(w.icon,wx+4*s,wy+(wh-16*s)/2,fg,s)
                ax=wx+txo/2+ww/2 if w.align=="CENTER"else(wx+ww-6*s if w.align=="RIGHT"else wx+6*s+txo); self.hmi_canvas.create_text(ax,wy+wh/2,text=w.text,anchor="center"if w.align=="CENTER"else("e"if w.align=="RIGHT"else"w"),fill=fg,font=fnt); ii+=1
            if (not live) and idx==self.hmi_selected_idx:
                x1,y1,x2,y2=self._wbbox(w); sx1,sy1,sx2,sy2=x1*s,y1*s,x2*s,y2*s
                self.hmi_canvas.create_rectangle(sx1-2,sy1-2,sx2+2,sy2+2,outline="#facc15",dash=(3,2),width=2)
                if self._is_resizable(w): self.hmi_canvas.create_rectangle(sx2-5,sy2-5,sx2+4,sy2+4,fill="#facc15",outline="#000")
        self.hmi_canvas.create_text(cw-6,8,text=f"P{pi+1} ({int(s*100)}%)",anchor="ne",fill="#94a3b8",font=("Consolas",8,"bold"))

    # --- Sim & Online USB ---
    def _force_sim_var(self):
        vn, vv = self.v_force_var.get().strip(), self.v_force_val.get().strip()
        if not vn or not vv: return
        try: iv = int(vv)
        except ValueError: return
        if self.online_running and self.online_ser is not None:
            try: self.online_ser.write(f"@SET {vn}={iv}\n".encode("utf-8"))
            except Exception as e: messagebox.showerror("Lỗi gửi lệnh", str(e))
            return
        vu = vn.upper()
        if vu.startswith("X"): self.simulator.inputs[vn] = bool(iv)
        elif vu.startswith("Y"): self.simulator.outputs[vn] = bool(iv)
        elif vu.startswith("AI"): self.simulator.analogs[vn] = iv
        elif vu.startswith("D"): self.simulator.regs[vn] = iv
        else: self.simulator.bits[vn] = bool(iv)
        self._update_sim_watch()

    def toggle_online_monitor(self): self.stop_online_monitor() if self.online_running else self.start_online_monitor()
    def start_online_monitor(self):
        if not HAS_SERIAL: messagebox.showinfo("Thiếu pyserial","Chạy: pip install pyserial"); return
        if self.sim_running: self.stop_simulation()
        port = self.var_port.get().strip()
        try: self.online_ser = serial.Serial(port, 115200, timeout=0.05)
        except Exception as e: messagebox.showerror("Lỗi COM", str(e)); return
        self.online_running = True; self.simulator.reset()
        self.btn_online.configure(text="⏹ Ngắt", bg=THEME["danger"]); self.open_sim_window()
        if self._alive(self.win_sim): self.sim_banner.configure(text=f"● ONLINE ({port} @ 115200)", bg="#dbeafe", fg="#1e40af")
        self._update_status_bar(); self._online_tick()

    def stop_online_monitor(self):
        self.online_running = False
        if self.online_after_id: self.root.after_cancel(self.online_after_id); self.online_after_id = None
        if self.online_ser:
            try: self.online_ser.close()
            except Exception: pass
            self.online_ser = None
        self.btn_online.configure(text="📡 Online", bg="#0369a1")
        if self._alive(self.win_sim): self.sim_banner.configure(text="● ĐANG DỪNG", bg="#e2e8f0", fg="#334155")
        self._update_status_bar(); self.redraw_canvas()

    def _online_tick(self):
        if not self.online_running or not self.online_ser: return
        try:
            while self.online_ser.in_waiting > 0:
                line = self.online_ser.readline().decode("utf-8",errors="ignore").strip()
                if line.startswith("@PLC "):
                    for kv in line[5:].split(","):
                        if "=" in kv:
                            k, v = kv.split("=",1); k = k.strip()
                            try: iv = int(v.strip())
                            except ValueError: continue
                            ku = k.upper()
                            if ku.startswith("X"): self.simulator.inputs[k]=bool(iv)
                            elif ku.startswith("Y"): self.simulator.outputs[k]=bool(iv)
                            elif ku.startswith("AI"): self.simulator.analogs[k]=iv
                            elif ku.startswith("D"): self.simulator.regs[k]=iv
                            elif ku.startswith("T"): self.simulator.timers.setdefault(k,{"type":"TON","Q":False,"et":0})["Q"]=bool(iv)
                            elif ku.startswith("C"):
                                cs=self.simulator.counters.setdefault(k,{"cv":0,"pv":1,"Q":False}); cs["cv"]=iv; cs["Q"]=(iv>=cs["pv"])
                            else: self.simulator.bits[k]=bool(iv)
                    self.redraw_canvas(); self._redraw_hmi_tft(); self._update_sim_watch()
        except Exception: self.stop_online_monitor(); return
        self.online_after_id = self.root.after(60, self._online_tick)

    def _rebuild_sim_controls(self):
        if not self._alive(self.win_sim): return
        for f in (self.sim_di_frame, self.sim_ai_frame, self.sim_led_frame):
            for w in f.winfo_children(): w.destroy()
        self.sim_in_buttons.clear(); self.sim_ai_vars.clear(); self.sim_ai_val_labels.clear(); self.sim_led_items.clear()
        ik, ak, ok = collect_all_io(self.project)
        if ik:
            gf = ttk.Frame(self.sim_di_frame); gf.pack(fill=tk.X)
            for i, x in enumerate(ik):
                st = self.simulator.inputs.get(x, False)
                b = tk.Button(gf, text=f"{x}:{'ON' if st else 'OFF'}", width=9, bg=THEME["emerald"] if st else "#e2e8f0", fg="white" if st else "#1e293b", font=("Segoe UI",8,"bold"), relief=tk.FLAT, pady=3, command=lambda n=x: self._toggle_sim_in(n))
                b.grid(row=i//4, column=i%4, padx=2, pady=2, sticky="w"); self.sim_in_buttons[x] = b
        am = max(1, int(self.project.config.adc_max))
        for a in ak:
            rw = ttk.Frame(self.sim_ai_frame); rw.pack(fill=tk.X, pady=1)
            ttk.Label(rw,text=f"{a}({self.project.config.analogs.get(a,'?')}):",width=11).pack(side=tk.LEFT)
            cur = min(am, self.simulator.analogs.get(a,0)); iv = tk.IntVar(value=cur); self.sim_ai_vars[a] = iv
            ttk.Scale(rw,from_=0,to=am,orient=tk.HORIZONTAL,variable=iv,command=lambda v,n=a:self._on_sim_ai(n,v)).pack(side=tk.LEFT,fill=tk.X,expand=True,padx=4)
            lb = tk.Label(rw,text=f"{cur}/{am}",width=9,bg="#e2e8f0",font=("Consolas",8,"bold")); lb.pack(side=tk.RIGHT); self.sim_ai_val_labels[a] = lb
        if ok:
            lg = ttk.Frame(self.sim_led_frame); lg.pack(fill=tk.X)
            for i, y in enumerate(ok):
                cf = ttk.Frame(lg); cf.grid(row=i//4, column=i%4, padx=5, pady=2, sticky="w")
                cv = tk.Canvas(cf,width=18,height=18,bg=THEME["sidebar_bg"],highlightthickness=0); cv.pack(side=tk.LEFT)
                cid = cv.create_oval(2,2,16,16,fill="#94a3b8",outline="#475569")
                lb = tk.Label(cf,text=f"{y}({self.project.config.outputs.get(y,'?')})",bg=THEME["sidebar_bg"],font=("Segoe UI",8,"bold")); lb.pack(side=tk.LEFT,padx=2)
                self.sim_led_items[y] = (cv, cid, lb)

    def _toggle_sim_in(self, n):
        nv = not self.simulator.inputs.get(n, False); self.simulator.inputs[n] = nv
        if n in self.sim_in_buttons: self.sim_in_buttons[n].configure(text=f"{n}:{'ON' if nv else 'OFF'}", bg=THEME["emerald"] if nv else "#e2e8f0", fg="white" if nv else "#1e293b")

    def _on_sim_ai(self, n, v):
        try:
            iv = int(float(v)); self.simulator.analogs[n] = iv
            if n in self.sim_ai_val_labels: self.sim_ai_val_labels[n].configure(text=f"{iv}/{self.project.config.adc_max}")
        except ValueError: pass

    def toggle_simulation(self): self.stop_simulation() if self.sim_running else self.start_simulation()

    def start_simulation(self):
        if self.online_running: self.stop_online_monitor()
        self.clear_selection(); self.sim_running = True; self.simulator.reset()
        self.open_sim_window()
        for a, iv in self.sim_ai_vars.items(): self.simulator.analogs[a] = iv.get()
        self._rebuild_sim_controls(); self.btn_sim.configure(text="■ Dừng", bg=THEME["danger"])
        if self._alive(self.win_sim): self.sim_banner.configure(text="● ĐANG MÔ PHỎNG (Live + HMI TFT)", bg="#dcfce7", fg="#166534")
        self._update_status_bar(); self._sim_tick()

    def stop_simulation(self):
        self.sim_running = False
        if self.sim_after_id: self.root.after_cancel(self.sim_after_id); self.sim_after_id = None
        self.btn_sim.configure(text="▶ Mô phỏng", bg=THEME["emerald_dark"])
        if self._alive(self.win_sim):
            self.sim_banner.configure(text="● ĐANG DỪNG", bg="#e2e8f0", fg="#334155")
            for cv, cid, _ in self.sim_led_items.values(): cv.itemconfig(cid, fill="#94a3b8")
        self._update_status_bar(); self.redraw_canvas(); self._redraw_hmi_tft()

    def _sim_tick(self):
        if not self.sim_running: return
        self.simulator.step(self.project); self.redraw_canvas(); self._redraw_hmi_tft(); self._update_sim_watch()
        self.sim_after_id = self.root.after(45, self._sim_tick)

    def _update_sim_watch(self):
        if not self._alive(self.win_sim): return
        for y, (cv, cid, _) in self.sim_led_items.items():
            on = self.simulator.outputs.get(y,False) or (self.simulator.pwm.get(y,0)>0)
            for st in self.simulator.plsy.values():
                if st["pin"]==y and st["active"] and not st["done"] and st["freq"]>0: on=(int(time.monotonic()*10)%2==0); break
            cv.itemconfig(cid, fill="#10b981" if on else "#94a3b8")
        flt = self.v_watch_filter.get().strip().upper(); lines = []
        if self.simulator.bits: lines.append("[BIT M*] " + " | ".join(f"{m}:{'ON'if self.simulator.bits[m]else'OFF'}" for m in sorted(self.simulator.bits,key=_natural_sort_key)))
        if self.simulator.regs: lines.append("[D*] " + " | ".join(f"{d}={self.simulator.regs[d]}" for d in sorted(self.simulator.regs,key=_natural_sort_key)))
        if self.simulator.timers: lines.append("[TIMER] " + " | ".join(f"{t}({self.simulator.timers[t].get('type','TON')}):{'ON'if self.simulator.timers[t]['Q']else'OFF'} {self.simulator.timers[t]['et']}ms" for t in sorted(self.simulator.timers,key=_natural_sort_key)))
        if self.simulator.counters: lines.append("[COUNTER] " + " | ".join(f"{c}:{self.simulator.counters[c]['cv']}/{self.simulator.counters[c]['pv']}" for c in sorted(self.simulator.counters,key=_natural_sort_key)))
        if self.simulator.pwm: lines.append("[PWM] " + " | ".join(f"{p}={v}" for p,v in sorted(self.simulator.pwm.items())))
        if self.simulator.plsy:
            for st in self.simulator.plsy.values(): lines.append(f"[{st['mode']} {st['pin']}] {'XONG'if st['done']else('CHAY'if st['active']else'DUNG')} F={st['cur_f']}/{st['freq']}Hz {st['sent']}/{st['target']}")
        if flt: lines = [ln for ln in lines if flt in ln.upper()]
        self.sim_watch_text.configure(state="normal"); self.sim_watch_text.delete("1.0",tk.END)
        self.sim_watch_text.insert(tk.END, "\n".join(lines) if lines else "Dang giam sat..."); self.sim_watch_text.configure(state="disabled")

    # --- Sync IO & Config ---
    def _sync_all_windows(self):
        self.var_port.set(self.project.config.port)
        self._sync_hmi_ui_from_project(); self._rebuild_sim_controls()
        if self._alive(self.win_io):
            c = self.project.config
            self.var_mcu.set(c.mcu_name); self.var_fqbn.set(c.fqbn); self.var_scan.set(str(c.scan_ms))
            self.var_act_low.set(c.input_active_low); self.var_ret_en.set(c.retentive_enabled); self.var_ret_regs.set(c.retentive_regs)
            self.var_online_en.set(c.online_mon_enabled); self.var_avrdude.set(c.avrdude_path); self.var_baud.set(c.upload_baud or "Auto")
            self.lbl_mcu_hint.configure(text=MCU_PROFILES.get(c.mcu_name, MCU_PROFILES["Tùy chỉnh (Custom FQBN)"])["hint"])
            self._sync_io_table()

    def on_mcu_selected(self, _=None):
        prof = MCU_PROFILES.get(self.var_mcu.get())
        if not prof: return
        self._push_undo(); self.project.config.mcu_name = self.var_mcu.get()
        if prof["fqbn"]: self.var_fqbn.set(prof["fqbn"])
        self.project.config.adc_max = prof["adc_max"]; self.lbl_mcu_hint.configure(text=prof["hint"]); self.apply_io_win_config(); self._rebuild_sim_controls()

    def apply_io_win_config(self):
        if not self._alive(self.win_io): return
        try:
            c = self.project.config
            c.mcu_name, c.fqbn, c.port = self.var_mcu.get(), self.var_fqbn.get().strip(), self.var_port.get().strip()
            c.scan_ms = max(1, int(self.var_scan.get().strip()))
            c.input_active_low, c.retentive_enabled, c.retentive_regs, c.online_mon_enabled = self.var_act_low.get(), self.var_ret_en.get(), self.var_ret_regs.get().strip(), self.var_online_en.get()
            c.avrdude_path, c.upload_baud = self.var_avrdude.get().strip(), self.var_baud.get()
            self._save_local_settings(); self.refresh_all()
        except Exception as e: messagebox.showerror("Lỗi cấu hình", str(e), parent=self.win_io)

    def _sync_io_table(self):
        if not self._alive(self.win_io): return
        for i in self.io_tree.get_children(): self.io_tree.delete(i)
        cmts = self.project.config.tag_comments
        rows = [(k,"INPUT",self.project.config.inputs[k],cmts.get(k,"")) for k in sorted(self.project.config.inputs,key=_natural_sort_key)]
        rows += [(k,"ANALOG_IN",self.project.config.analogs[k],cmts.get(k,"")) for k in sorted(self.project.config.analogs,key=_natural_sort_key)]
        rows += [(k,"OUTPUT",self.project.config.outputs[k],cmts.get(k,"")) for k in sorted(self.project.config.outputs,key=_natural_sort_key)]
        for i,r in enumerate(rows): self.io_tree.insert("",tk.END,values=r,tags=("even"if i%2==0 else"odd",))

    def on_io_select(self, _):
        s = self.io_tree.selection()
        if s:
            v = self.io_tree.item(s[0],"values")
            if len(v)>=3: self.v_io_var.set(v[0]); self.v_io_type.set(v[1]); self.v_io_pin.set(v[2]); self.v_io_cmt.set(v[3] if len(v)>3 else "")

    def add_or_update_io(self):
        vr,md,pn,cm = self.v_io_var.get().strip(),self.v_io_type.get().strip(),self.v_io_pin.get().strip(),self.v_io_cmt.get().strip()
        if not vr or not pn: return
        self._push_undo()
        for d in (self.project.config.inputs,self.project.config.outputs,self.project.config.analogs): d.pop(vr,None)
        (self.project.config.inputs if md=="INPUT"else(self.project.config.analogs if md=="ANALOG_IN"else self.project.config.outputs))[vr]=pn
        if cm: self.project.config.tag_comments[vr]=cm
        else: self.project.config.tag_comments.pop(vr,None)
        self._sync_io_table(); self._rebuild_sim_controls(); self.refresh_all()

    def delete_selected_io(self):
        s = self.io_tree.selection()
        if not s: return
        vr, md, *_ = self.io_tree.item(s[0],"values"); self._push_undo()
        (self.project.config.inputs if md=="INPUT"else(self.project.config.analogs if md=="ANALOG_IN"else self.project.config.outputs)).pop(vr,None)
        self._sync_io_table(); self._rebuild_sim_controls(); self.refresh_all()

    # --- File & Ladder Canvas ---
    def _update_title(self): self.root.title(f"PLC + HMI Studio Pro — [{os.path.basename(self.current_file) if self.current_file else 'Chưa đặt tên'}{'*' if self.is_dirty else ''}]")
    def _confirm_discard(self):
        if not self.is_dirty: return True
        a = messagebox.askyesnocancel("Chưa lưu","Lưu thay đổi hiện tại?")
        if a is None: return False
        if a: self.save_project(); return not self.is_dirty
        return True

    def new_project(self):
        if self.sim_running: self.stop_simulation()
        if not self._confirm_discard(): return
        self.project = PLCProject.create_blank(self.project.config, self.project.hmi); self.current_file = None; self.is_dirty = False
        self.undo_stack.clear(); self.redo_stack.clear(); self.selected_cells.clear(); self.selected_vwires.clear(); self.simulator.reset()
        self._sync_all_windows(); self.refresh_all(False)

    def load_project(self):
        if self.sim_running: self.stop_simulation()
        if not self._confirm_discard(): return
        p = filedialog.askopenfilename(filetypes=[("PLC JSON","*.json"),("All","*.*")])
        if not p: return
        try:
            with open(p,"r",encoding="utf-8") as f: self.project = PLCProject.from_json(f.read())
            self.current_file, self.is_dirty = p, False; self.undo_stack.clear(); self.redo_stack.clear()
            self.selected_cells.clear(); self.selected_vwires.clear(); self.simulator.reset()
            self._sync_all_windows(); self.refresh_all(False)
        except Exception as e: messagebox.showerror("Lỗi",str(e))

    def save_project(self):
        if self.current_file:
            with open(self.current_file,"w",encoding="utf-8") as f: f.write(self.project.to_json())
            self.is_dirty = False; self._update_title()
        else: self.save_project_as()

    def save_project_as(self):
        p = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("PLC JSON","*.json")])
        if p: self.current_file = p; self.save_project()

    def _on_close(self):
        if self.sim_running: self.stop_simulation()
        if self.online_running: self.stop_online_monitor()
        self._save_local_settings()
        if self._confirm_discard(): self.root.destroy()

    def _select_tool(self, code):
        self.active_tool.set(code)
        for k, b in self.tool_buttons.items():
            b.configure(bg=THEME["accent"]if k==code else"#edf2f6", fg="#fff"if k==code else THEME["text_main"], font=("Segoe UI",8,"bold")if k==code else("Segoe UI",8))
        self.redraw_canvas(); self._update_status_bar()

    def _populate_cpp_win(self):
        if not self._alive(self.win_cpp): return
        code, warns = transpile_to_cpp(self.project)
        self.cpp_text.delete("1.0", tk.END); self.cpp_text.insert(tk.END, code)
        for t in ("comment","preproc","keyword","api","number"): self.cpp_text.tag_remove(t,"1.0",tk.END)
        for t,p in [("comment",r"//[^\n]*"),("preproc",r"^\s*#\w+.*$"),("keyword",r"\b(void|bool|long|int|float|double|char|int8_t|uint8_t|uint16_t|unsigned|struct|switch|case|break|default|if|else|return|const|static|true|false)\b"),
                    ("api",r"\b(pinMode|digitalRead|digitalWrite|analogRead|analogWrite|constrain|millis|micros|snprintf|cos|sin|F|HIGH|LOW|INPUT|INPUT_PULLUP|OUTPUT|Serial|EEPROM|Preferences|TimerTON|TimerTOF|CounterCTU|PulseGen|HmiKey|tft)\b"),
                    ("number",r"\b(?:0x[0-9A-Fa-f]+|\d+(?:\.\d+)?(?:f|UL|L)?)\b")]:
            for m in re.finditer(p, code, re.MULTILINE): self.cpp_text.tag_add(t, f"1.0+{m.start()}c", f"1.0+{m.end()}c")
        self.warn_label.configure(text=("⚠ Cảnh báo:\n• "+"\n• ".join(warns))if warns else"✔ Cú pháp Ladder & HMI hợp lệ.", bg="#fef2f2"if warns else"#dcfce7", fg="#991b1b"if warns else"#166534")

    def _update_status_bar(self):
        c = self.project.config
        self.lbl_status_left.configure(text=f"MCU: {c.mcu_name} | COM: {c.port} | Quét: {c.scan_ms}ms | Zoom: {int(self.zoom*100)}%")
        if self.online_running: self.lbl_status_right.configure(text="● ONLINE USB", fg="#1d4ed8")
        elif self.sim_running: self.lbl_status_right.configure(text="● ĐANG MÔ PHỎNG", fg=THEME["emerald_dark"])
        elif self.selected_cells:
            idx,r,col=min(self.selected_cells); tool=self.active_tool.get()
            self.lbl_status_right.configure(text=f"{tool} • Rung {idx+1}, hàng {r+1}, cột {col+1} • ←↑↓→ di chuyển | Enter sửa | Space NO/NC | Del xóa",fg=THEME["accent"])
        else:
            self.lbl_status_right.configure(text=f"Vẽ: {self.active_tool.get()} • F1–F12 chọn nhanh • Ctrl+Shift+N rung • Enter sửa • W nối dây",fg="#475569")

    def redraw_canvas(self):
        self.canvas.delete("all"); self.rung_bounds.clear(); cw, ch = self._cw(), self._ch()
        live = (self.sim_running or self.online_running); yc, show_vn, mw = TOP_PAD, (self.active_tool.get()=="VWIRE"), 1020
        for idx, rung in enumerate(self.project.rungs):
            yt, yb = yc+26, yc+26+rung.rows*ch; rx = RAIL_X+rung.cols*cw; mw = max(mw, rx+40); self.rung_bounds.append((yt, yb))
            self.canvas.create_rectangle(RAIL_X,yc+2,RAIL_X+72,yc+22,fill="#eff6ff",outline="#bfdbfe")
            self.canvas.create_text(RAIL_X+36,yc+12,text=f"Rung {idx+1}",font=("Segoe UI",9,"bold"),fill="#1d4ed8")
            self.canvas.create_text(RAIL_X+82,yc+12,text=rung.comment or"(Double-click ghi chú)",anchor="w",font=("Segoe UI",8,"italic"),fill="#475569"if rung.comment else"#94a3b8")
            self.canvas.create_line(RAIL_X,yt,RAIL_X,yb,width=4,fill=THEME["emerald"]if live else"#1e40af"); self.canvas.create_line(rx,yt,rx,yb,width=3,fill="#64748b")
            for r in range(rung.rows):
                y1, cy = yt+r*ch, yt+r*ch+ch//2
                for c in range(rung.cols):
                    x1, x2, cx = RAIL_X+c*cw, RAIL_X+(c+1)*cw, RAIL_X+c*cw+cw//2; sel = (not live)and((idx,r,c)in self.selected_cells)
                    self.canvas.create_rectangle(x1,y1,x2,y1+ch,fill="#dbeafe"if sel else"",outline="#2563eb"if sel else"#f1f5f9",width=2 if sel else 1)
                    self._draw_cell(rung.cells[r][c],x1,x2,cx,cy,live and self.simulator.node_power.get((idx,r,c),False),live and self.simulator.cell_active.get((idx,r,c),False))
            for r in range(rung.rows-1):
                cyt, cyb = yt+r*ch+ch//2, yt+(r+1)*ch+ch//2
                for k in range(rung.cols+1):
                    vx = RAIL_X+k*cw
                    if rung.v_wires[r][k]:
                        von, vsel = live and self.simulator.node_power.get((idx,r,k),False), (not live)and((idx,r,k)in self.selected_vwires)
                        self.canvas.create_line(vx,cyt,vx,cyb,width=3 if(von or vsel)else 2,fill=THEME["emerald"]if von else("#2563eb"if vsel else"#1e293b"))
                    elif show_vn: self.canvas.create_oval(vx-4,(cyt+cyb)//2-4,vx+4,(cyt+cyb)//2+4,fill="#f59e0b",outline="#fff")
            yc = yb+24
        self.canvas.configure(scrollregion=(0,0,mw,yc+20))

    def _draw_cell(self, cell, x1, x2, cx, cy, in_on, out_on):
        et = cell.elem_type
        if et=="EMPTY": return
        ci,co,wi,wo = THEME["emerald"]if in_on else"#334155", THEME["emerald"]if out_on else"#334155", 3 if in_on else 2, 3 if out_on else 2
        live = (self.sim_running or self.online_running); cmt = self.project.config.tag_comments.get(cell.var.strip(),"")
        if et=="WIRE": self.canvas.create_line(x1,cy,x2,cy,width=wo,fill=co); return
        if et in("NO","NC","R_TRIG","F_TRIG"):
            self.canvas.create_line(x1,cy,cx-10,cy,width=wi,fill=ci); self.canvas.create_line(cx+10,cy,x2,cy,width=wo,fill=co)
            self.canvas.create_line(cx-10,cy-10,cx-10,cy+10,width=wo,fill=co); self.canvas.create_line(cx+10,cy-10,cx+10,cy+10,width=wo,fill=co)
            if et=="NC": self.canvas.create_line(cx-8,cy+9,cx+8,cy-9,width=2,fill=THEME["emerald"]if out_on else"#ef4444")
            if et in("R_TRIG","F_TRIG"): self.canvas.create_text(cx,cy,text="P"if et=="R_TRIG"else"N",font=("Segoe UI",9,"bold"),fill="#7c3aed")
            else:
                self.canvas.create_text(cx,cy-19,text=cell.var,font=("Segoe UI",8,"bold"),fill="#0f766e")
                if cmt: self.canvas.create_text(cx,cy+19,text=cmt[:10],font=("Segoe UI",7),fill="#64748b")
        elif et in("COIL","SET","RESET","ALT"):
            self.canvas.create_line(x1,cy,cx-15,cy,width=wi,fill=ci); self.canvas.create_line(cx+15,cy,x2,cy,width=wo,fill=co)
            cbg="#a7f3d0"if(live and self.simulator._get_contact(cell.var))else"#fff"; self.canvas.create_oval(cx-13,cy-11,cx+13,cy+11,fill=cbg,outline="")
            self.canvas.create_arc(cx-15,cy-11,cx-2,cy+11,start=90,extent=180,style=tk.ARC,width=wi,outline=ci); self.canvas.create_arc(cx+2,cy-11,cx+15,cy+11,start=-90,extent=180,style=tk.ARC,width=wi,outline=ci)
            if et!="COIL": self.canvas.create_text(cx,cy,text={"SET":"S","RESET":"R","ALT":"⇄"}[et],font=("Segoe UI",8,"bold"),fill="#dc2626")
            self.canvas.create_text(cx,cy-19,text=cell.var,font=("Segoe UI",8,"bold"),fill="#1d4ed8")
            if cmt: self.canvas.create_text(cx,cy+19,text=cmt[:10],font=("Segoe UI",7),fill="#64748b")
        elif et in("TON","TOF","CTU"):
            self.canvas.create_line(x1,cy,cx-28,cy,width=wi,fill=ci); self.canvas.create_line(cx+28,cy,x2,cy,width=wo,fill=co)
            self.canvas.create_rectangle(cx-28,cy-17,cx+28,cy+17,fill="#a7f3d0"if out_on else("#fef3c7"if in_on else"#eff6ff"),outline="#2563eb",width=2)
            self.canvas.create_text(cx,cy-6,text=f"{et} {cell.var}",font=("Segoe UI",8,"bold"),fill="#1e3a8a"); self.canvas.create_text(cx,cy+7,text=f"{cell.param}{''if et=='CTU'else'ms'}",font=("Consolas",8),fill="#334155")
        elif et in("MATH","SCALE"):
            self.canvas.create_line(x1,cy,cx-36,cy,width=wi,fill=ci); self.canvas.create_line(cx+36,cy,x2,cy,width=wo,fill=co)
            self.canvas.create_rectangle(cx-36,cy-17,cx+36,cy+17,fill="#a7f3d0"if in_on else("#fef3c7"if et=="SCALE"else"#fffbeb"),outline="#d97706",width=2)
            if et=="SCALE": self.canvas.create_text(cx,cy-6,text=f"SCL {cell.var}"[:12],font=("Segoe UI",7,"bold"),fill="#b45309"); self.canvas.create_text(cx,cy+6,text=f"←{cell.src1}"[:12],font=("Consolas",7),fill="#334155")
            else:
                osym={"MOV":"=","ADD":"+","SUB":"-","MUL":"*","DIV":"/"}.get(cell.op,"=")
                self.canvas.create_text(cx,cy-6,text=f"{cell.op}{'↑'if cell.pulse_edge else''} {cell.var}"[:12],font=("Segoe UI",7,"bold"),fill="#b45309")
                self.canvas.create_text(cx,cy+6,text=(f"{cell.src1}"if cell.op=="MOV"else f"{cell.src1}{osym}{cell.src2}")[:12],font=("Consolas",7),fill="#334155")
        elif et=="CMP":
            self.canvas.create_line(x1,cy,cx-34,cy,width=wi,fill=ci); self.canvas.create_line(cx+34,cy,x2,cy,width=wo,fill=co)
            self.canvas.create_rectangle(cx-34,cy-15,cx+34,cy+15,fill="#a7f3d0"if out_on else"#faf5ff",outline="#7e22ce",width=2)
            self.canvas.create_text(cx,cy,text=f"{cell.var}{cell.op}{cell.src1}"[:12],font=("Consolas",8,"bold"),fill="#581c87")
        elif et=="PWM":
            self.canvas.create_line(x1,cy,cx-34,cy,width=wi,fill=ci); self.canvas.create_line(cx+34,cy,x2,cy,width=wo,fill=co)
            self.canvas.create_rectangle(cx-34,cy-16,cx+34,cy+16,fill="#a7f3d0"if in_on else"#ecfeff",outline="#0891b2",width=2)
            self.canvas.create_text(cx,cy-6,text=f"PWM {cell.var}",font=("Segoe UI",7,"bold"),fill="#155e75"); self.canvas.create_text(cx,cy+6,text=f"D:{cell.src1}"[:11],font=("Consolas",7),fill="#334155")
        elif et in("PLSY","PLSR"):
            self.canvas.create_line(x1,cy,cx-38,cy,width=wi,fill=ci); self.canvas.create_line(cx+38,cy,x2,cy,width=wo,fill=co)
            self.canvas.create_rectangle(cx-38,cy-18,cx+38,cy+18,fill="#a7f3d0"if out_on else("#fef3c7"if in_on else"#ecfdf5"),outline="#059669",width=2)
            self.canvas.create_text(cx,cy-7,text=f"{et} {cell.var}",font=("Segoe UI",7,"bold"),fill="#065f46"); self.canvas.create_text(cx,cy+6,text=f"F:{cell.src1} N:{cell.src2}"[:13],font=("Consolas",7),fill="#334155")

    def _hit_test(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        for idx, (yt, yb) in enumerate(self.rung_bounds):
            if yt<=y<=yb: return idx, x, y-yt, yt
            if yt-24<=y<yt: return idx, x, -1, yt
        return None, x, y, 0

    def _collect_box_hits(self, x0, y0, x1, y1):
        cw,ch=self._cw(),self._ch(); bx1,bx2,by1,by2=min(x0,x1),max(x0,x1),min(y0,y1),max(y0,y1); hc,hv=set(),set()
        for idx,(yt,yb) in enumerate(self.rung_bounds):
            if yb<by1 or yt>by2: continue
            rg=self.project.rungs[idx]
            for r in range(rg.rows):
                if yt+(r+1)*ch>=by1 and yt+r*ch<=by2:
                    for c in range(rg.cols):
                        if RAIL_X+(c+1)*cw>=bx1 and RAIL_X+c*cw<=bx2: hc.add((idx,r,c))
            for r in range(rg.rows-1):
                if yt+(r+1)*ch+ch//2>=by1 and yt+r*ch+ch//2<=by2:
                    for k in range(rg.cols+1):
                        if bx1<=RAIL_X+k*cw<=bx2: hv.add((idx,r,k))
        return hc, hv

    def on_canvas_motion(self, event):
        if self.is_dragging: return
        self.canvas.delete("hover_overlay"); idx, x, ry, yt = self._hit_test(event)
        if idx is None or ry<0: return
        rg,cw,ch,tl=self.project.rungs[idx],self._cw(),self._ch(),self.active_tool.get()
        if tl=="VWIRE":
            k,r=round((x-RAIL_X)/cw),int((ry-ch/2)//ch)
            if 0<=k<=rg.cols and 0<=r<rg.rows-1: self.canvas.create_line(RAIL_X+k*cw,yt+r*ch+ch//2,RAIL_X+k*cw,yt+(r+1)*ch+ch//2,width=4,fill="#f59e0b",dash=(4,2),tags="hover_overlay")
        else:
            c,r=int((x-RAIL_X)//cw),int(ry//ch)
            if 0<=r<rg.rows and 0<=c<rg.cols: self.canvas.create_rectangle(RAIL_X+c*cw+2,yt+r*ch+2,RAIL_X+(c+1)*cw-2,yt+(r+1)*ch-2,outline="#ef4444"if tl=="EMPTY"else"#3b82f6",width=2,dash=(4,2),tags="hover_overlay")

    def on_canvas_press(self, event):
        self.canvas.focus_set()
        if self.sim_running: self.stop_simulation()
        self.drag_start, self.is_dragging = (self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)), False

    def on_canvas_drag(self, event):
        if self.drag_start is None:
            return
        tl = self.active_tool.get()
        if tl == "WIRE":
            idx, x, ry, _ = self._hit_test(event)
            if idx is not None and ry >= 0:
                rg = self.project.rungs[idx]
                c, r = int((x - RAIL_X) // self._cw()), int(ry // self._ch())
                if 0 <= r < rg.rows and 0 <= c < rg.cols and rg.cells[r][c].elem_type == "EMPTY":
                    if not self.is_dragging:
                        self._push_undo()
                        self.is_dragging = True
                    rg.cells[r][c] = Cell("WIRE")
                    self.redraw_canvas()
            return
        if tl in ("NO","NC","R_TRIG","F_TRIG"):
            idx,x,ry,_=self._hit_test(event)
            if idx is not None and ry>=0:
                rg=self.project.rungs[idx]; c,r=int((x-RAIL_X)//self._cw()),int(ry//self._ch())
                if 0<=r<rg.rows and 0<=c<rg.cols and rg.cells[r][c].elem_type=="EMPTY":
                    if not self.is_dragging: self._push_undo(); self.is_dragging=True
                    cell=Cell(tl) if tl in ("R_TRIG","F_TRIG") else self._make_quick_cell(tl)
                    rg.cells[r][c]=cell; self.selected_cells.add((idx,r,c)); self.redraw_canvas()
            return
        if tl not in ("SELECT", "EMPTY"):
            return
        sx, sy = self.drag_start
        cx, cy = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        if not self.is_dragging and (abs(cx - sx) > 5 or abs(cy - sy) > 5):
            self.is_dragging = True
            self.canvas.delete("hover_overlay")
        if not self.is_dragging:
            return
        self.canvas.delete("marquee")
        self.canvas.delete("drag_sel_overlay")
        cw, ch = self._cw(), self._ch()
        bc, fc = ("#ef4444", "#fee2e2") if tl == "EMPTY" else ("#2563eb", "#dbeafe")
        for i, r, c in self._collect_box_hits(sx, sy, cx, cy)[0]:
            yt = self.rung_bounds[i][0]
            self.canvas.create_rectangle(
                RAIL_X + c * cw + 1, yt + r * ch + 1,
                RAIL_X + (c + 1) * cw - 1, yt + (r + 1) * ch - 1,
                outline=bc, fill=fc, stipple="gray25", width=2, tags="drag_sel_overlay"
            )
        self.canvas.create_rectangle(sx, sy, cx, cy, outline=bc, width=2, dash=(5, 3), tags="marquee")

    def on_canvas_release(self, event):
        self.canvas.delete("marquee")
        self.canvas.delete("drag_sel_overlay")
        tl = self.active_tool.get()
        if self.is_dragging and tl == "WIRE":
            self.is_dragging, self.drag_start = False, None
            self.refresh_all()
            return
        if self.is_dragging and tl in ("NO","NC","R_TRIG","F_TRIG"):
            self.is_dragging,self.drag_start=False,None; self.selected_vwires.clear(); self.refresh_all(); return
        if self.is_dragging and self.drag_start is not None and tl in ("SELECT", "EMPTY"):
            sx, sy = self.drag_start
            ex, ey = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
            self.is_dragging, self.drag_start = False, None
            hc, hv = self._collect_box_hits(sx, sy, ex, ey)
            if tl == "EMPTY":
                if any(self.project.rungs[i].cells[r][c].elem_type != "EMPTY" for i, r, c in hc) or any(self.project.rungs[i].v_wires[r][k] for i, r, k in hv):
                    self._push_undo()
                    for i, r, c in hc:
                        self.project.rungs[i].cells[r][c] = Cell("EMPTY")
                    for i, r, k in hv:
                        self.project.rungs[i].v_wires[r][k] = False
                    self.selected_cells.clear()
                    self.selected_vwires.clear()
                    self.refresh_all()
            else:
                self.selected_cells, self.selected_vwires = hc, hv
                self.redraw_canvas()
                self._update_status_bar()
            return
        self.is_dragging, self.drag_start = False, None
        self._handle_single_click(event)

    def on_canvas_right_click(self, event):
        if self.sim_running:
            return
        idx, x, ry, _ = self._hit_test(event)
        if idx is not None and ry >= 0:
            c, r = int((x - RAIL_X) // self._cw()), int(ry // self._ch())
            rg = self.project.rungs[idx]
            if 0 <= r < rg.rows and 0 <= c < rg.cols and (idx, r, c) not in self.selected_cells:
                self.selected_cells = {(idx, r, c)}
                self.redraw_canvas()
        self.ctx_menu.tk_popup(event.x_root, event.y_root)

    def _handle_single_click(self, event):
        idx, x, ry, _ = self._hit_test(event)
        if idx is None or ry < 0:
            self.clear_selection()
            return
        rg, cw, ch, tl = self.project.rungs[idx], self._cw(), self._ch(), self.active_tool.get()
        if tl == "VWIRE":
            k, r = round((x - RAIL_X) / cw), int((ry - ch / 2) // ch)
            if 0 <= k <= rg.cols and 0 <= r < rg.rows - 1:
                self._push_undo()
                rg.v_wires[r][k] = not rg.v_wires[r][k]
                self.selected_cells.clear()
                self.selected_vwires.clear()
                self.refresh_all()
            return
        c, r = int((x - RAIL_X) // cw), int(ry // ch)
        if not (0 <= r < rg.rows and 0 <= c < rg.cols):
            return
        if tl == "SELECT":
            self.selected_cells = {(idx, r, c)}
            self.selected_vwires.clear()
            self.redraw_canvas()
            self._update_status_bar()
            return
        if tl == "EMPTY":
            if rg.cells[r][c].elem_type != "EMPTY":
                self._push_undo()
                rg.cells[r][c] = Cell("EMPTY")
                self.selected_cells.clear()
                self.refresh_all()
            return
        nc = None
        if tl in ("WIRE", "R_TRIG", "F_TRIG"):
            nc = Cell(tl)
        elif tl == "MATH":
            nc = MathDialog(self.root).result
        elif tl == "SCALE":
            nc = ScaleDialog(self.root).result
        elif tl == "CMP":
            nc = CmpDialog(self.root).result
        elif tl == "PWM":
            nc = PwmDialog(self.root, outs=collect_all_io(self.project)[2] or ["Y0"]).result
        elif tl in ("PLSY", "PLSR"):
            nc = PulseDialog(self.root, tl, outs=collect_all_io(self.project)[2] or ["Y0"]).result
        else:
            nc = self._make_quick_cell(tl)
        if nc is None:
            return
        self._push_undo()
        rg.cells[r][c] = nc
        self.selected_cells = {(idx, r, c)}
        self.selected_vwires.clear()
        self.refresh_all()

    def _make_quick_cell(self, tool):
        dv=self.quick_var.get().strip() or "X0"
        if tool in ("TON","TOF") and not dv.upper().startswith("T"): dv="T0"
        elif tool=="CTU" and not dv.upper().startswith("C"): dv="C0"
        elif tool in ("COIL","SET","RESET","ALT") and dv.upper().startswith("X"): dv="M0" if tool=="ALT" else "Y0"
        return Cell(tool,dv,10 if tool=="CTU" else 1000)

    def _edit_cell(self, idx, r, c):
        rg = self.project.rungs[idx]
        cell = rg.cells[r][c]
        if cell.elem_type in ("EMPTY", "WIRE", "R_TRIG", "F_TRIG"):
            return
        res = None
        if cell.elem_type == "MATH":
            res = MathDialog(self.root, cell).result
        elif cell.elem_type == "SCALE":
            res = ScaleDialog(self.root, cell).result
        elif cell.elem_type == "CMP":
            res = CmpDialog(self.root, cell).result
        elif cell.elem_type == "PWM":
            res = PwmDialog(self.root, cell, collect_all_io(self.project)[2] or ["Y0"]).result
        elif cell.elem_type in ("PLSY", "PLSR"):
            res = PulseDialog(self.root, cell.elem_type, cell, collect_all_io(self.project)[2] or ["Y0"]).result
        else:
            nv = simpledialog.askstring("Sửa biến", "Tên biến (X0, Y0, M0, T0, C0):", initialvalue=cell.var, parent=self.root)
            if nv is None:
                return
            np = cell.param
            if cell.elem_type in ("TON", "TOF", "CTU"):
                np = simpledialog.askinteger("Thông số", "PV:" if cell.elem_type == "CTU" else "ms:", initialvalue=cell.param, minvalue=1, parent=self.root)
                if np is None:
                    return
            self._push_undo()
            cell.var = nv.strip() or cell.var
            cell.param = np
            self.refresh_all()
            return
        if res:
            self._push_undo()
            rg.cells[r][c] = res
            self.refresh_all()

    def on_canvas_double_click(self, event):
        if self.sim_running:
            self.stop_simulation()
        idx, x, ry, _ = self._hit_test(event)
        if idx is None:
            return
        rg = self.project.rungs[idx]
        if ry < 0:
            nc = simpledialog.askstring("Ghi chú Rung", f"Chú thích Rung {idx+1}:", initialvalue=rg.comment, parent=self.root)
            if nc is not None:
                self._push_undo()
                rg.comment = nc.strip()
                self.refresh_all()
            return
        c, r = int((x - RAIL_X) // self._cw()), int(ry // self._ch())
        if 0 <= r < rg.rows and 0 <= c < rg.cols:
            self._edit_cell(idx, r, c)

    def refresh_all(self, mark_dirty: bool = True):
        if mark_dirty:
            self.is_dirty = True
        self._update_title()
        self.redraw_canvas()
        self._redraw_hmi_tft()
        if not self.sim_running and not self.online_running:
            self._rebuild_sim_controls()
        _, warns = transpile_to_cpp(self.project)
        if warns:
            self.lbl_diag.configure(text=f"⚠ {len(warns)} cảnh báo (Click xem)", bg="#fef2f2", fg="#991b1b")
        else:
            self.lbl_diag.configure(text="✔ Cú pháp hợp lệ", bg="#dcfce7", fg="#166534")
        self._populate_cpp_win()
        self._update_status_bar()

    def refresh_com_ports(self):
        ports, txt = scan_com_ports()
        if ports:
            self.cb_top_port.configure(values=ports)
            if self.var_port.get().strip() not in ports:
                self.var_port.set(ports[0])
                self._on_top_port_change()
            self.lbl_status_right.configure(text=f"Tìm thấy: {', '.join(ports)}", fg=THEME["emerald_dark"])
        else:
            messagebox.showinfo("Quét cổng COM", txt or "Không tìm thấy cổng COM nào.")

    def export_cpp(self):
        code, _ = transpile_to_cpp(self.project)
        p = filedialog.asksaveasfilename(defaultextension=".ino", filetypes=[("Arduino", "*.ino"), ("C++", "*.cpp")])
        if p:
            with open(p, "w", encoding="utf-8") as f:
                f.write(code)
            messagebox.showinfo("Thành công", f"Đã xuất ra:\n{p}")

    def run_build(self, do_upload: bool):
        if self.sim_running:
            self.stop_simulation()
        if self.online_running:
            self.stop_online_monitor()
        self._on_top_port_change()
        if self._alive(self.win_io):
            self.apply_io_win_config()
        code, warns = transpile_to_cpp(self.project)
        self.open_log_window()
        self.log_text.delete("1.0", tk.END)
        if warns:
            self.log_text.insert(tk.END, "=== CANH BAO ===\n" + "\n".join(warns) + "\n\n")
        self.log_text.insert(tk.END, "Dang xu ly...\n")
        self.root.update()
        ok, log = compile_and_upload(code, self.project.config, do_upload)
        self.log_text.insert(tk.END, log + "\n")
        if ok:
            messagebox.showinfo("Thành công", "Hoàn tất!", parent=self.win_log)
        else:
            messagebox.showerror("Thất bại", "Xem chi tiết tại cửa sổ Build Log.", parent=self.win_log)
    


if __name__ == "__main__":
    root = tk.Tk()
    app = LadderIDEApp(root)
    root.mainloop()
