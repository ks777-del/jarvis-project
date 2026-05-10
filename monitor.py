import psutil

def check_system():
    cpu = psutil.cpu_percent()

    if cpu > 80:
        return f"Warning: CPU usage is {cpu}%"

    return None