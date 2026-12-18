: > proxy.log
python3 -I proxy-rec.py >> proxy.log 2>&1 & pp=$!
trap 'kill $pp; pkill -P $$; systemctl stop llama-secondary.service llama-embed.service' EXIT
sleep 3
python3 -I phase6.py
