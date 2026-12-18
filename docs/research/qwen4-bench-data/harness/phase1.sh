free_mib(){ echo $(( ($(cat /sys/class/drm/card2/device/mem_info_vram_total)-$(cat /sys/class/drm/card2/device/mem_info_vram_used))/1048576 )); }
gtt(){ echo $(( $(cat /sys/class/drm/card2/device/mem_info_gtt_used)/1048576 )); }
start(){ HIP_VISIBLE_DEVICES=1 LLAMA_SET_ROWS=1 /usr/local/lib/llama.cpp-hip/llama-server --models-preset $1 --models-max 1 --no-models-autoload --host 127.0.0.1 --port 18099 > router.log 2>&1 & pid=$!; sleep 5
g0=$(gtt); curl -s -X POST 127.0.0.1:18099/models/load -H 'Content-Type: application/json' -d '{"model":"qwen4-35b-a3b"}' >/dev/null
for i in $(seq 150); do s=$(curl -s 127.0.0.1:18099/models | python3 -I -c 'import json,sys;print([m["status"]["value"] for m in json.load(sys.stdin)["data"] if m["id"]=="qwen4-35b-a3b"][0])'); [ $s = loading ] || break; sleep 2; done
echo "$1 load=$s vram_free_MiB=$(free_mib) gtt_added_MiB=$(( $(gtt)-g0 ))"; }
stop(){ kill $pid; wait $pid 2>/dev/null; }
trap 'kill $pid $pp 2>/dev/null' EXIT
rm -rf capA; cp -r cap capA
start router-test.ini; python3 -I replay3.py A; stop
for n in 0 2 4 6 8; do sed -i "/^\[qwen4-35b-a3b\]/,\$s/^n-cpu-moe = .*/n-cpu-moe = $n/" router-b.ini; start router-b.ini
  [ $s = loaded ] && [ $(free_mib) -ge 700 ] && break; stop; done
echo "B uses n-cpu-moe=$n"
rm -rf cap; : > proxy.log
python3 -I proxy-rec.py >> proxy.log 2>&1 & pp=$!
sleep 2
python3 -I -c '
import subprocess
exec(open("ladder.py").read().split("for n,name")[0])
ok=0
for i in range(48):
    o=subprocess.run([H+"/.local/opt/opencode-2.6.3/opencode","run","--standalone","Without using tools, name each shape in the attached image, its colour and side.","--file","shapes.png"],cwd="e2e",env=build(0),stdin=subprocess.DEVNULL,capture_output=True,text=True,timeout=900).stdout.lower()
    ok+="red" in o and "blue" in o
print(f"B real opencode runs: {ok}/48",flush=True)'
kill $pp
rm -rf capA; cp -r cap capA; python3 -I replay3.py B; stop
