import tkinter as tk
from tkinter import ttk
import ttkbootstrap as ttkb
import serial
import serial.tools.list_ports
import threading
import time

class ATTool:
    def __init__(self, root):
        self.root = root
        self.root.title("串口AT指令发送工具")
        self.root.geometry("1400x900")
        
        # 设置ttkbootstrap主题
        self.style = ttkb.Style(theme="cosmo")
        
        # 串口对象
        self.serial_port = None
        self.is_connected = False
        
        # 当前选择的模块类型
        self.module_type = "quectel"  # 默认移远模块
        
        # 按钮引用，用于控制状态
        self.quectel_buttons = []
        self.meige_buttons = []
        
        # 创建主框架
        self.main_frame = ttk.Frame(self.root, padding=20)
        self.main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建串口选择区域
        self.create_serial_section()
        
        # 创建初始化指令区域
        self.create_init_section()
        
        # 创建常用指令区域
        self.create_common_section()
        
        # 创建日志显示区域
        self.create_log_section()
        
        # 创建自定义指令区域
        self.create_custom_section()
        
        # 初始化串口列表
        self.update_serial_ports()
        
        # 初始化按钮状态
        self.update_module_type()
        
    def create_serial_section(self):
        """创建串口选择区域"""
        section_frame = ttk.LabelFrame(self.main_frame, text="串口设置", padding=10)
        section_frame.pack(fill=tk.X, pady=10)
        
        # 串口选择
        serial_frame = ttk.Frame(section_frame)
        serial_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(serial_frame, text="串口选择：", width=10).pack(side=tk.LEFT, padx=5)
        
        self.serial_var = tk.StringVar()
        self.serial_combo = ttk.Combobox(serial_frame, textvariable=self.serial_var, width=40)
        self.serial_combo.pack(side=tk.LEFT, padx=5)
        
        # 刷新串口按钮
        ttk.Button(serial_frame, text="刷新", command=self.update_serial_ports).pack(side=tk.LEFT, padx=5)
        
        # 连接/断开按钮
        self.connect_btn = ttk.Button(serial_frame, text="连接", command=self.toggle_connection)
        self.connect_btn.pack(side=tk.LEFT, padx=5)
        
        # 模块类型选择
        module_frame = ttk.Frame(section_frame)
        module_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(module_frame, text="模块类型：", width=10).pack(side=tk.LEFT, padx=5)
        
        self.module_var = tk.StringVar(value="quectel")
        ttk.Radiobutton(module_frame, text="移远", variable=self.module_var, value="quectel", command=self.update_module_type).pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(module_frame, text="美格", variable=self.module_var, value="meige", command=self.update_module_type).pack(side=tk.LEFT, padx=10)
    
    def update_module_type(self):
        """更新模块类型"""
        self.module_type = self.module_var.get()
        
        # 控制按钮状态
        if self.module_type == "quectel":
            # 启用移远模块按钮，禁用美格模块按钮
            for btn in self.quectel_buttons:
                btn.config(state=tk.NORMAL)
            for btn in self.meige_buttons:
                btn.config(state=tk.DISABLED)
        else:
            # 启用美格模块按钮，禁用移远模块按钮
            for btn in self.quectel_buttons:
                btn.config(state=tk.DISABLED)
            for btn in self.meige_buttons:
                btn.config(state=tk.NORMAL)
    
    def update_serial_ports(self):
        """更新串口列表"""
        ports = serial.tools.list_ports.comports()
        port_list = []
        
        # 筛选AT名称的串口，优先显示
        at_ports = []
        other_ports = []
        
        for port in ports:
            port_info = f"{port.device} ({port.description})"
            if "AT" in port.description or "at" in port.description:
                at_ports.append(port_info)
            else:
                other_ports.append(port_info)
        
        port_list = at_ports + other_ports
        
        self.serial_combo['values'] = port_list
        if port_list:
            self.serial_combo.current(0)
    
    def toggle_connection(self):
        """切换串口连接状态"""
        if not self.is_connected:
            # 连接串口
            selected_port = self.serial_var.get()
            if not selected_port:
                self.log_message("错误", "请选择串口")
                return
            
            # 提取串口号
            port_name = selected_port.split(' ')[0]
            
            try:
                self.serial_port = serial.Serial(
                    port=port_name,
                    baudrate=115200,
                    timeout=1
                )
                self.is_connected = True
                self.connect_btn.config(text="断开")
                self.log_message("信息", f"成功连接串口: {port_name}")
                
                # 启动接收线程
                self.receive_thread = threading.Thread(target=self.receive_data, daemon=True)
                self.receive_thread.start()
                
            except Exception as e:
                self.log_message("错误", f"连接失败: {str(e)}")
        else:
            # 断开串口
            if self.serial_port:
                try:
                    self.serial_port.close()
                    self.is_connected = False
                    self.connect_btn.config(text="连接")
                    self.log_message("信息", "串口已断开")
                except Exception as e:
                    self.log_message("错误", f"断开失败: {str(e)}")
    
    def receive_data(self):
        """接收串口数据"""
        while self.is_connected:
            try:
                if self.serial_port.in_waiting > 0:
                    data = self.serial_port.read(self.serial_port.in_waiting)
                    try:
                        data_str = data.decode('utf-8', errors='replace')
                        self.log_message("接收", data_str.strip())
                    except Exception as e:
                        self.log_message("错误", f"解码失败: {str(e)}")
                time.sleep(0.1)
            except Exception as e:
                if self.is_connected:
                    self.log_message("错误", f"接收数据失败: {str(e)}")
                break
    
    def send_command(self, command):
        """发送AT指令"""
        if not self.is_connected:
            self.log_message("错误", "请先连接串口")
            return
        
        try:
            # 发送指令
            full_command = command + '\r\n'
            self.serial_port.write(full_command.encode('utf-8'))
            self.log_message("发送", command)
        except Exception as e:
            self.log_message("错误", f"发送失败: {str(e)}")

    def send_command_sequence(self, commands, delay=0.2):
        """按顺序发送多条AT指令"""
        for command in commands:
            self.send_command(command)
            time.sleep(delay)
    
    def create_init_section(self):
        """创建初始化指令区域"""
        section_frame = ttk.LabelFrame(self.main_frame, text="初始化指令(按顺序点击发送)", padding=10)
        section_frame.pack(fill=tk.X, pady=10)
        
        # 移远模块初始化
        quectel_frame = ttk.Frame(section_frame)
        quectel_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(quectel_frame, text="移远模块：", width=20).pack(side=tk.LEFT, padx=5)
        
        # 网卡模式设置
        btn = ttk.Button(quectel_frame, text="设置MBIM网卡模式：AT+QCFG=\"usbnet\",2", 
                   command=lambda: self.send_command('AT+QCFG="usbnet",2'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
         # 热插拔设置
        btn = ttk.Button(quectel_frame, text="开启热插拔-低电平：AT+QSIMDET=1,0", 
                   command=lambda: self.send_command('AT+QSIMDET=1,0'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
        
        
        # 模块重启
        btn = ttk.Button(quectel_frame, text="模块重启：AT+CFUN=1,1", 
                   command=lambda: self.send_command('AT+CFUN=1,1'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
       
        # 移远模块（MT30专用）：
        quectel_frame = ttk.Frame(section_frame)
        quectel_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(quectel_frame, text="移远模块（MT30专用）：", width=20).pack(side=tk.LEFT, padx=5)
        
        # MT30 专用指令
        btn = ttk.Button(quectel_frame, text="设置RNDIS网卡模式：AT+QCFG=\"usbnet\",3", 
                   command=lambda: self.send_command('AT+QCFG="usbnet",3'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
         # 热插拔设置
        btn = ttk.Button(quectel_frame, text="开启热插拔-低电平：AT+QSIMDET=1,0", 
                   command=lambda: self.send_command('AT+QSIMDET=1,0'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
        btn = ttk.Button(quectel_frame, text="模块重启：AT+CFUN=1,1", 
                   command=lambda: self.send_command('AT+CFUN=1,1'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
        
        btn = ttk.Button(quectel_frame, text="PDP拨号：AT+QNETDEVCTL=1,3,1", 
                   command=lambda: self.send_command('AT+QNETDEVCTL=1,3,1'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
        
        
        # 美格模块初始化
        meige_frame = ttk.Frame(section_frame)
        meige_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(meige_frame, text="美格模块：", width=20).pack(side=tk.LEFT, padx=5)
        
        # MBIM网卡模式设置
        btn = ttk.Button(meige_frame, text="设置MBIM网卡模式：AT+SER=7,1", 
                   command=lambda: self.send_command('AT+SER=7,1'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.meige_buttons.append(btn)
    
    def create_common_section(self):
        """创建常用指令区域"""
        section_frame = ttk.LabelFrame(self.main_frame, text="常用指令", padding=10)
        section_frame.pack(fill=tk.X, pady=10)
        
        # 第一行指令（移远模块）
        row1_frame = ttk.Frame(section_frame)
        row1_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(row1_frame, text="移远模块：", width=10).pack(side=tk.LEFT, padx=5)
        
        btn = ttk.Button(row1_frame, text="开启热插拔-高电平：AT+QSIMDET=1,1", 
                   command=lambda: self.send_command('AT+QSIMDET=1,1'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
        
        btn = ttk.Button(row1_frame, text="查询信号强度：AT+CSQ", 
                   command=lambda: self.send_command('AT+CSQ'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
        
        btn = ttk.Button(row1_frame, text="模块重启：AT+CFUN=1,1", 
                   command=lambda: self.send_command('AT+CFUN=1,1'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
        
        btn = ttk.Button(row1_frame, text="恢复出厂：AT+QPRTPARA=3", 
                   command=lambda: self.send_command('AT+QPRTPARA=3'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
        
        btn = ttk.Button(row1_frame, text="查询热插拔：AT+QSIMDET?", 
                   command=lambda: self.send_command('AT+QSIMDET?'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
       
        # 第二行指令（移远模块 附加命令）
        row2_frame = ttk.Frame(section_frame)
        row2_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(row2_frame, text="移远模块：", width=10).pack(side=tk.LEFT, padx=5)
        
        btn = ttk.Button(row2_frame, text="查询固件版本：AT+GMR", 
                   command=lambda: self.send_command('AT+GMR'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.quectel_buttons.append(btn)
       
        # 第三行指令（美格模块）
        row3_frame = ttk.Frame(section_frame)
        row3_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(row3_frame, text="美格模块：", width=10).pack(side=tk.LEFT, padx=5)
        
        btn = ttk.Button(row3_frame, text="RMNET模式：AT+SER=1,1", 
                   command=lambda: self.send_command('AT+SER=1,1'))
        btn.pack(side=tk.LEFT, padx=5, pady=5)
        self.meige_buttons.append(btn)
    
    def create_log_section(self):
        """创建日志显示区域"""
        section_frame = ttk.LabelFrame(self.main_frame, text="日志显示", padding=10)
        section_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 日志文本框
        self.log_text = tk.Text(section_frame, wrap=tk.WORD, height=10)
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=5)
        
        # 配置颜色标签
        self.log_text.tag_config("error", foreground="red")
        self.log_text.tag_config("info", foreground="orange")
        self.log_text.tag_config("send", foreground="black")
        self.log_text.tag_config("receive", foreground="green")
        
        # 滚动条
        scrollbar = ttk.Scrollbar(self.log_text, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)
    
    def log_message(self, type_, message):
        """记录日志"""
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] [{type_}] {message}\n"
        
        # 根据类型应用不同的颜色标签
        tag = "send"  # 默认黑色
        if type_ == "错误":
            tag = "error"
        elif type_ == "信息":
            tag = "info"
        elif type_ == "接收":
            tag = "receive"
        
        self.log_text.insert(tk.END, log_entry, tag)
        self.log_text.see(tk.END)
    
    def create_custom_section(self):
        """创建自定义指令区域"""
        section_frame = ttk.LabelFrame(self.main_frame, text="自定义指令", padding=10)
        section_frame.pack(fill=tk.X, pady=10)
        
        # 自定义指令输入
        input_frame = ttk.Frame(section_frame)
        input_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(input_frame, text="指令：", width=10).pack(side=tk.LEFT, padx=5)
        
        self.custom_cmd_var = tk.StringVar()
        custom_entry = ttk.Entry(input_frame, textvariable=self.custom_cmd_var, width=80)
        custom_entry.pack(side=tk.LEFT, padx=5)
        
        # 发送按钮
        ttk.Button(input_frame, text="发送", 
                   command=lambda: self.send_command(self.custom_cmd_var.get())).pack(side=tk.LEFT, padx=5)

if __name__ == "__main__":
    root = ttkb.Window(themename="cosmo")
    app = ATTool(root)
    root.mainloop()
