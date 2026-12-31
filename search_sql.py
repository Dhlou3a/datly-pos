
import os

file_path = r"c:\Users\amin\Desktop\Datly\caisse.py"
print(f"Searching in {file_path}...")

try:
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        found = False
        for i, line in enumerate(f):
            if "INSERT INTO" in line or "UPDATE" in line:
                print(f"{i+1}: {line.strip()[:100]}") # Print first 100 chars
                found = True
        if not found:
            print("No SQL usage found.")
except Exception as e:
    print(f"Error: {e}")
