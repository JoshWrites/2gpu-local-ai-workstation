: > proxy.log
python3 -I proxy-rec.py >> proxy.log 2>&1 & pp=$!
systemctl start llama-secondary.service llama-embed.service
trap 'kill $pp; pkill -P $$ ; systemctl stop llama-secondary.service llama-embed.service' EXIT
sleep 20
python3 -I phase3.py "$1"
