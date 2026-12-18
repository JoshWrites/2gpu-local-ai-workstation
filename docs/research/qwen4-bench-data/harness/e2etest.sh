systemctl start llama-secondary.service llama-embed.service
set -a; HIP_VISIBLE_DEVICES=1; LLAMA_SET_ROWS=1; set +a
/usr/local/lib/llama.cpp-hip/llama-server --models-preset e2e.ini --models-max 1 --no-models-autoload --host 127.0.0.1 --port 11434 > e2e-server.log 2>&1 & sp=$!
trap 'kill $sp; pkill -P $$; systemctl stop llama-secondary.service llama-embed.service' EXIT
sleep 20
python3 -I e2etest.py
