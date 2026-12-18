exec(open('phase8.py').read().split("for ctx in (262144,524288):")[0])
D='spec-type = draft-dflash2\nspec-draft-n-max = 7\nmodel-draft = /var/lib/llama-models/qwen4-35b-a3b-dflash/dflash-Qwen4-35B-A3B-Q4_K_M.gguf\n'
for ctx in (262144,524288):
    run(f'Q4KM+cache+dflash2 ctx={ctx}',qm,ctx,'plain',T2+D)
    print('  ',sh("grep -iE 'dflash|speculative|draft' step.log | grep -iE 'error|fail|not init|initiali' | head -4"),flush=True)
print('DONE dflash',flush=True)
