import os
import psutil

def open_notepad():
    os.system("start notepad")

def shutdown():
    os.system("shutdown /s /t 1")

def cpu_usage():
    return f"CPU usage is {psutil.cpu_percent()}%"
