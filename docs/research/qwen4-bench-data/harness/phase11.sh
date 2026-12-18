until grep -qE 'DONE mtp-alloc|Traceback' "$1" 2>/dev/null; do sleep 20; done
sleep 30
: > proxy.log
python3 -I proxy-rec.py >> proxy.log 2>&1 & pp=$!
trap 'kill $pp; pkill -P $$' EXIT
sleep 3
python3 -I phase11.py
