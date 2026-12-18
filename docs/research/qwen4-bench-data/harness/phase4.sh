: > proxy.log
python3 -I proxy-rec.py >> proxy.log 2>&1 & pp=$!
trap 'kill $pp; pkill -P $$' EXIT
sleep 3
python3 -I phase4.py
