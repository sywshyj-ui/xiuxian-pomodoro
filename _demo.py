"""演示截图脚本: 用 xvfb 启动 pomodoro,操作后截屏"""
import subprocess, time, os, sys, threading
os.environ["DISPLAY"] = ":99"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 预先伪造一些进度数据让境界栏更好看
import json
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cultivation_data.json")
with open(DATA_FILE, "w", encoding="utf-8") as f:
    json.dump({"total": 26, "today": 3, "today_date": "", "history": {}}, f)

import tkinter as tk
import pomodoro

root = tk.Tk()
app = pomodoro.PomodoroApp(root)

shots = []
def snap(name, delay):
    time.sleep(delay)
    path = f"/sessions/busy-nice-cori/mnt/cc专用/demo_{name}.png"
    subprocess.run(["import", "-window", "root", path])
    print("拍摄:", path)
    shots.append(path)

def script():
    # 1. 待命截图
    snap("01_idle", 1.5)
    # 2. 打开 鸟叫/虫鸣/轻音乐
    root.after(0, lambda: (app.sound_vars["birds"].set(True), app.sound_vars["insects"].set(True), app.sound_vars["music"].set(True)))
    # 3. 点击 入定
    root.after(100, app.start)
    snap("02_running", 1.2)
    # 4. 几秒后再截
    snap("03_running2", 2.5)
    # 退出
    root.after(0, root.quit)

threading.Thread(target=script, daemon=True).start()
root.mainloop()
print("完成")
