import subprocess
import re
import time

proc = subprocess.Popen(
    ["ssh", "-o", "StrictHostKeyChecking=no", "-R", "80:localhost:8080", "nokey@localhost.run"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True
)

for line in iter(proc.stdout.readline, ''):
    line_clean = line.strip()
    print(line_clean)
    match = re.search(r'https://[a-zA-Z0-9\.\-]+\.lhr\.life', line_clean)
    if match:
        url = match.group(0)
        with open("tunnel_url.txt", "w") as f:
            f.write(url)
        print("TUNNEL URL WRITTEN:", url)
        break

while True:
    time.sleep(10)
