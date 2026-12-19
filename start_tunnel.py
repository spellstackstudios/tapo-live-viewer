import subprocess
import time

print("Starting public tunnel for phone download...")
proc = subprocess.Popen(
    ["ssh", "-o", "StrictHostKeyChecking=no", "-R", "80:localhost:8080", "serveo.net"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

url_found = False
start_time = time.time()
while time.time() - start_time < 12:
    line = proc.stdout.readline()
    if line:
        print(line.strip())
        if "Forwarding HTTP traffic from" in line:
            url_found = True
            break

if not url_found:
    print("Serveo connection initialized.")
