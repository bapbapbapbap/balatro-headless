S=~/balatro-work/cplus3-proof; mkdir -p ~/tries/f; . ~/balatro/venv/bin/activate; cd ~/tries/f; rm -f u*.out
if pgrep -f finish_copy.py >/dev/null; then echo "finish run is playing; not starting"; tail -3 ~/balatro-work/cplus3-machine/finish/finish.log | cut -c1-200; exit; fi
for x in 0 1.5 3; do for k in 1 2 3 4; do (timeout 110 python3 $S/gap_test.py $x $k > u$x-$k.out 2>&1) & done; done; wait
python3 - <<'P'
import json,glob
for x in ('0','1.5','3'):
    z={}
    for f in glob.glob(f'u{x}-*.out'):
        try:
            for k,v in json.loads(open(f).read().splitlines()[-1]).items(): z[k]=z.get(k,0)+v
        except Exception as e: print(f,open(f).read()[-300:])
    print('reroll pay',x,z)
P
