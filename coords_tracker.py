import pyautogui
import keyboard
import time
import json

print("🟢 Jarvis Coordinate Tracker Started")
print("👉 Move mouse to position and press 'C' to capture")
print("👉 Press 'Q' to quit\n")

saved_coords = []

try:
    while True:
        x, y = pyautogui.position()
        print(f"X: {x} | Y: {y}", end="\r")

        # Press C to capture coordinate
        if keyboard.is_pressed('c'):
            print(f"\n📍 Captured: X={x}, Y={y}")
            saved_coords.append({"x": x, "y": y})
            time.sleep(0.5)  # prevent spam

        # Press Q to quit
        if keyboard.is_pressed('q'):
            break

except KeyboardInterrupt:
    pass

# Save to file
if saved_coords:
    with open("coords.json", "w") as f:
        json.dump(saved_coords, f, indent=4)
    print("\n💾 Coordinates saved to coords.json")

print("\n🔴 Tracker Stopped")