import json,os,random,sys,time
R=os.path.expanduser('~/balatro/cplus3-machine');sys.path[:0]=[R+'/'+d for d in('tools','train','harness')]
import torch;torch.set_num_threads(1)
from argparse import Namespace
import goals,math
from play_save import load
from common import rand_seed
from rewards import REWARDS
from rollout import play_games
W=os.path.expanduser('~/balatro-work');X=float(sys.argv[1]);k=sys.argv[2]
args,sim,model,it=load(Namespace(weights=W+'/runs/v7xs-add7/best.pt',src=os.path.expanduser('~/balatro/local/source'),temp=0.0))
sim.env.set_profile(json.load(open(W+'/cplus3-machine/finish/c06.json')));sim.reset('AAAAAAAA','b_blue',1)
T={'j_dna','j_ceremonial','j_baron','j_pareidolia','j_family','j_troubadour','j_turtle_bean','j_vagabond'}
al=goals.compile_stakes(sim,set(),[]);ps={p.joker:p for p in al.values() if p.joker in T}
class S(goals.Stake):
    def start(s,r):super().start(r);s.seen=set();s.can=set();s.had=set();s.rer=0
    def choose(s,sim,pol,o,a):
        if sim.H.g_makers is None:sim.env.lua.execute(goals.LUA,sim.H)
        st=sim.H.state_name();s.had|=set(sim.env.jokers_held())&T
        if st!='SELECTING_HAND':
            off={f'{q} {i}':c for q,i,c in(l.split() for l in str(sim.H.g_offers()).split('\n') if l)}
            D=[str(sim.H.action_desc(i+1)) for i in range(len(o['act']))]
            s.seen|={c for c in off.values() if c in T};s.can|={off.get(d) for d in D}&T
            b=super().choose(sim,pol,o,a)
            if X and st=='SHOP' and 'reroll' in D and b==a and not {off.get(d) for d in D}&(T-set(sim.env.jokers_held())):
                i=D.index('reroll');p=pol.probs(o)
                if math.log(max(p[i],1e-9))+X>math.log(max(p[a],1e-9)):b=i
            s.rer+=D[b]=='reroll';return b
        return a
c=S(lambda:ps,4.0,.25);args.back,args.stake,args.chooser='b_blue',8,c;state=model.state_dict();t=time.time();n=0;z=dict(games=0,wins=0,seen=0,can=0,had=0,ante8=0,held8=0,wonwith=0,rerolls=0)
while time.time()-t<78:
    n+=1;ep=play_games(sim,model,REWARDS[args.reward],random.Random(0),args,0,(state,[rand_seed(random.Random(f'fun-{k}-{n}'))],'eval',it,0),set())[0]
    h=set(sim.env.jokers_held())&T;w=ep['progress']['won'];z['games']+=1;z['wins']+=w;z['seen']+=len(c.seen);z['can']+=len(c.can);z['had']+=len(c.had);z['rerolls']+=c.rer
    if ep['progress']['ante']>=8:z['ante8']+=1;z['held8']+=len(h)
    if w:z['wonwith']+=len(set(ep['jokers_held'])&T)
print(json.dumps(z))
