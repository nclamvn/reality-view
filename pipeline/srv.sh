pgrep -f "http.server 8765" >/dev/null || (cd /home/claude/work/rv/web && nohup python3 -m http.server 8765 >/dev/null 2>&1 &)
sleep 1
