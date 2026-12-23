from time import sleep
import tkinter as tk
import RPi.GPIO as GPIO

class LCD:
    def __init__(self, pin_rs=27, pin_e=22, pins_db=(25, 24, 23, 18)):
        self.pin_rs = pin_rs
        self.pin_e = pin_e
        self.pins_db = list(pins_db)  # DB4, DB5, DB6, DB7

        GPIO.setwarnings(False)
        GPIO.setmode(GPIO.BCM)
        for pin in [self.pin_rs, self.pin_e] + self.pins_db:
            GPIO.setup(pin, GPIO.OUT)

        sleep(0.05)
        self.write4bits(0x33)
        self.write4bits(0x32)
        self.write4bits(0x28)  # 2 lines, 5x8 dots
        self.write4bits(0x0C)  # display on, cursor off
        self.write4bits(0x06)  # left to right
        self.clear()

    def clear(self):
        self.write4bits(0x01)
        sleep(0.003)

    def set_cursor(self, col, row):
        offsets = [0x00, 0x40]
        self.write4bits(0x80 | (col + offsets[row]))

    def write_line(self, row, text):
        clean = "".join(c if 32 <= ord(c) <= 126 else "?" for c in text)
        clean = clean[:16].ljust(16)
        self.set_cursor(0, row)
        for char in clean:
            self.write4bits(ord(char), True)

    def write4bits(self, bits, char_mode=False):
        GPIO.output(self.pin_rs, char_mode)
        for shift in (4, 0):
            nibble = (bits >> shift) & 0x0F
            for i, pin in enumerate(self.pins_db):
                GPIO.output(pin, bool(nibble & (1 << i)))
            self.pulse_enable()

    def pulse_enable(self):
        GPIO.output(self.pin_e, False)
        sleep(0.000001)
        GPIO.output(self.pin_e, True)
        sleep(0.000001)
        GPIO.output(self.pin_e, False)
        sleep(0.0001)

    def destroy(self):
        GPIO.cleanup([self.pin_rs, self.pin_e] + self.pins_db)

lcd = LCD()

root = tk.Tk()
root.title("LCD 1602")
root.geometry("540x370")
root.resizable(False, False)

line1_var = tk.StringVar(value="Hello!")
line2_var = tk.StringVar(value="Type something")
pending_update = None

def refresh_preview():
    preview1.config(text=line1_var.get().ljust(16))
    preview2.config(text=line2_var.get().ljust(16))
    count1.config(text=f"{len(line1_var.get())}/16")
    count2.config(text=f"{len(line2_var.get())}/16")

def update_lcd():
    global pending_update
    pending_update = None
    refresh_preview()
    lcd.write_line(0, line1_var.get())
    lcd.write_line(1, line2_var.get())

def schedule_update(*args):
    global pending_update
    refresh_preview()
    if pending_update is not None:
        root.after_cancel(pending_update)
    # Wait 200 ms after the last keypress so the LCD does not flicker
    pending_update = root.after(200, update_lcd)

def clear_all():
    line1_var.set("")
    line2_var.set("")
    line1_entry.focus_set()

def validate_length(new_text):
    return len(new_text) <= 16

def on_close():
    try:
        lcd.clear()
        lcd.destroy()
    finally:
        root.destroy()

tk.Label(root, text="Type your message", font=("DejaVu Sans", 16, "bold")).pack(pady=(14, 2))
tk.Label(root, text="It appears on the LCD as you type.").pack()

preview = tk.Frame(root, bg="#9fbf3f", relief="sunken", borderwidth=3)
preview.pack(padx=70, pady=14, fill="x")

preview_font = ("DejaVu Sans Mono", 20, "bold")
preview1 = tk.Label(preview, text="", font=preview_font, bg="#9fbf3f",
                    fg="#1a2a05", anchor="w", padx=10)
preview1.pack(fill="x")
preview2 = tk.Label(preview, text="", font=preview_font, bg="#9fbf3f",
                    fg="#1a2a05", anchor="w", padx=10)
preview2.pack(fill="x")

form = tk.Frame(root)
form.pack(padx=24, pady=4, fill="x")
form.columnconfigure(1, weight=1)

validate_cmd = (root.register(validate_length), "%P")

tk.Label(form, text="Line 1:").grid(row=0, column=0, sticky="w", pady=5)
line1_entry = tk.Entry(form, textvariable=line1_var, font=("DejaVu Sans", 14),
                       validate="key", validatecommand=validate_cmd)
line1_entry.grid(row=0, column=1, sticky="ew", padx=8, pady=5)
count1 = tk.Label(form, text="0/16", width=5)
count1.grid(row=0, column=2, pady=5)

tk.Label(form, text="Line 2:").grid(row=1, column=0, sticky="w", pady=5)
line2_entry = tk.Entry(form, textvariable=line2_var, font=("DejaVu Sans", 14),
                       validate="key", validatecommand=validate_cmd)
line2_entry.grid(row=1, column=1, sticky="ew", padx=8, pady=5)
count2 = tk.Label(form, text="0/16", width=5)
count2.grid(row=1, column=2, pady=5)

buttons = tk.Frame(root)
buttons.pack(pady=14)
tk.Button(buttons, text="Send now", width=14, command=update_lcd).pack(side="left", padx=6)
tk.Button(buttons, text="Clear", width=14, command=clear_all).pack(side="left", padx=6)

line1_var.trace_add("write", schedule_update)
line2_var.trace_add("write", schedule_update)
line1_entry.bind("<Return>", lambda event: line2_entry.focus_set())
line2_entry.bind("<Return>", lambda event: update_lcd())

root.protocol("WM_DELETE_WINDOW", on_close)
refresh_preview()
line1_entry.focus_set()
line1_entry.selection_range(0, tk.END)
root.after(100, update_lcd)
root.mainloop()