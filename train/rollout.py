"""Worker processes: play games with the current weights (training and eval), verify wins on the spot, and
replay saved games into training data (self-imitation)."""

import math
import os
import random
import signal
import sys
import time
import traceback

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import DISCARD, HAND_COL, PLAY, collate, game_config, rand_seed  # noqa: E402
from curriculum import CURRICULUM_ANTES  # noqa: E402
from explore import explore_sample  # noqa: E402
from model import EXPERT_HANDS, make_model, phase_member  # noqa: E402
from pins import (apply_pin, count_pin_move, early_pin, moe_min_plays, moe_pin_rate,  # noqa: E402
                  new_pin_stats, pin_vocab_id)
from rewards import REWARDS, build_shaping, shaping, step_discount, unlock_terms  # noqa: E402


# ---------------- workers ----------------

class NoLegalMove(RuntimeError):
    """The harness offered no move in a game that isn't over. record: the seed, the route to that point and the
    game's state there (H.stuck_report), enough to replay it (tools/stuck_probe.py)."""

    def __init__(self, record):
        super().__init__(f"no legal move: {record['seed']} {record['back']} stake {record['stake']} after "
                         f"{len(record['acts'])} moves, state {record['state']}")
        self.record = record

    def __reduce__(self):
        return NoLegalMove, (self.record,)


def round_rng(args, wid, it, gen):
    """The generator a worker draws a round's fresh game seeds from. By round, not by worker lifetime: one stream per
    worker started over whenever the workers did (a resume, a crash), and the run was dealt its first games again
    (docs/hypotheses-v7.md 2026-12-15). gen counts restarts, so a round played again gets new games."""
    return random.Random(f"games-{args.seed}-{wid}-{it}-{gen}")


SURVIVE = {"filtered": 0, "changed": 0}   # test G counts (eval with --survive), per process
STICKERS = {"filtered": 0, "changed": 0}  # test X counts (eval with --shun-stickers), per process
NOSKIP = {"filtered": 0, "changed": 0}    # skip test counts (eval with --no-skip), per process

def inject_at(args, kind):
    """Iterations where a fault is injected (testing the safety checks), e.g. --inject nan:3,crash:5"""
    out = set()
    for part in (args.inject or "").split(","):
        if part.startswith(kind + ":"):
            out.add(int(part.split(":")[1]))
    return out


def worker_main(wid, args, in_q, out_q):
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    torch.set_num_threads(1)
    try:
        from sim import Sim, sim_kwargs
        make_sim = lambda: Sim(args.src, args.mods, mode=args.actions, enc=args.enc, **sim_kwargs(args))
        sim = make_sim()
    except Exception:
        out_q.put(("error", wid, traceback.format_exc()))
        return
    model = make_model(args, len(sim.vocab))
    model.eval()
    reward_fn = REWARDS[args.reward]
    args.stuck_ends = True          # the trainer drops and logs a game with no legal move (train.py, keep_stuck)
    out_q.put(("ready", wid, sim.vocab))
    crash_at = inject_at(args, "crash")
    while True:
        msg = in_q.get()
        if msg is None:
            return
        ticket = msg[5]
        try:
            eps, sim = play_round(sim, make_sim, model, reward_fn, args, wid, msg[:5], crash_at)
            out_q.put(("done", wid, eps, ticket))
        except Exception:
            out_q.put(("error", wid, traceback.format_exc(), ticket))


def is_lua_error(e):
    return any(c.__name__ == "LuaError" for c in type(e).__mro__)     # by name: this file doesn't load lupa


def play_round(sim, make_sim, model, reward_fn, args, wid, msg, crash_at):
    """A worker's part of a round. On a Lua error it builds the game anew and plays the part once more: the same
    games with the same sampling, since both generators start from the round. A fault in the code fails again and
    goes up; a one-off doesn't cost the round (docs/hypotheses-v7.md 2026-12-16). Returns (episodes, the sim to go
    on with); after a retry the first episode carries the error under "fault", for the trainer's alert."""
    play = lambda s: play_games(s, model, reward_fn, round_rng(args, wid, msg[3], msg[4]), args, wid, msg, crash_at)
    try:
        return play(sim), sim
    except Exception as e:
        if not is_lua_error(e):
            raise
        fault = traceback.format_exc()
    sim = make_sim()
    eps = play(sim)
    if eps:
        eps[0]["fault"] = fault
    return eps, sim


def greedy_move(sim, model, args, o):
    """The policy's most likely move, for a rehearsal (rehearse.py): what an eval at temperature 0 plays, filters aside."""
    if getattr(args, "phase_split", False):
        o["member"] = phase_member(sim.H.state_name())
    with torch.no_grad():
        return int(model(*collate([o]))[0][0].argmax())


class Policy:
    """The policy at temperature 0, for a chooser (rehearse.py, unlock_search.py): policy(o) is its most likely move,
    policy.ranked(o) every move from most to least likely, policy.probs(o) their probabilities."""

    def __init__(self, sim, model, args):
        self.sim, self.model, self.args = sim, model, args

    def __call__(self, o):
        return greedy_move(self.sim, self.model, self.args, o)

    def probs(self, o):
        """Each move's probability at temperature 1 (the policy's own), as a list."""
        if getattr(self.args, "phase_split", False):
            o["member"] = phase_member(self.sim.H.state_name())
        with torch.no_grad():
            return [float(x) for x in torch.softmax(self.model(*collate([o]))[0][0], -1)]

    def ranked(self, o):
        if getattr(self.args, "phase_split", False):
            o["member"] = phase_member(self.sim.H.state_name())
        with torch.no_grad():
            return [int(i) for i in torch.argsort(self.model(*collate([o]))[0][0], descending=True)]


def base(text):
    """A move's text without its variant: the lead card of a play, the copied card of Death ("play 1,3,5 lead 3" -> "play 1,3,5"); the same rule
    as tools/cplus3_judge.py base."""
    return text.split(" lead ", 1)[0].split(" src ", 1)[0]


class NoMoveOffered(RuntimeError):
    """A decision with something hidden where no move of the dealt world is on the player's list: the deal showed the player something the real
    game doesn't (a deal bug, harness/view.lua H.deal)."""


class Decision(Policy):
    """Fair play's decision (docs/hypotheses-cplusplus.md, 2026-12-24, the player-view task): made in a world dealt from the player view
    (harness/view.lua H.deal), never in the real game. With nothing hidden one world is dealt (it differs from the real one only in the
    deck's order and the streams). With a card drawn face down and still unseen, or two or more jokers face down, `samples` worlds are dealt,
    each encoded as an ordinary state, and the policy's probabilities averaged over them (perfect-information sampling: add7 never saw an
    unknown face). open() leaves the game in sample 1 (dealt last), where the choosers read it; as a policy, this object answers for the
    decision's own observation with the averaged probabilities, and for any other (in a copy) with the model's own. close() puts the real game
    back. Each world is named by `name` (the attempt, the run's number, the decision count) and the sample's number, never the seed."""

    def __init__(self, sim, model, args, name, samples):
        super().__init__(sim, model, args)
        self.name, self.samples, self.o, self.k, self.hidden = name, max(1, int(samples)), None, 1, False
        self.offered = self.keep = None

    def _member(self, o):
        if getattr(self.args, "phase_split", False):
            o["member"] = phase_member(self.sim.H.state_name())
        return o

    def open(self):
        """(observation of sample 1, log of the averaged probabilities, mean value), the game left dealt as sample 1."""
        H = self.sim.H
        hidden_now = str(H.view_hidden())
        cards, jokers = map(int, hidden_now.split())
        self.hidden = bool(cards or jokers > 1)
        self.k = self.samples if self.hidden else 1
        # the player's own move list (what the screen lets them press), by base form: a move off it is never chosen (deal-sweep, 2026-12-25)
        self.offered = self.real_bases() if self.hidden else None
        ps, vs, texts = [], [], []
        for i in list(range(1, self.k)) + [0]:          # sample 1 (i = 0) last: the decision's choosers read it
            H.deal(f"{self.name}-{i}")
            o = self._member(self.sim.observe())
            if len(o["act"]):
                with torch.no_grad():
                    logits, v = self.model(*collate([o]))
                ps.append(torch.softmax(logits[0], -1) if self.k > 1 else logits[0])
                vs.append(float(v[0]))
                if self.k > 1:
                    texts.append(str(H.view_action_texts()).split("\n"))
            if i:
                H.undeal()
        self.o = o
        if not len(o["act"]):
            return o, None, None
        if self.k == 1:
            # one world: the model's own logits, so every order (ranked) is exactly the one it gives
            self.score = ps[0]
        else:
            # each of sample 1's moves: its mean probability over the worlds. The ordered moves offer a play once per lead card only where the
            # order changes the score, which depends on the cards dealt; where another world offers this move under another form, it counts
            # with the probability of playing those cards at all there
            mine = texts[-1]
            q = torch.zeros(len(mine), dtype=torch.float64)
            for p, ts in zip(ps, texts):
                exact, cards = {}, {}
                for t, x in zip(ts, p.tolist()):
                    exact[t] = x
                    cards[base(t)] = cards.get(base(t), 0.0) + x
                q += torch.tensor([exact[t] if t in exact else cards.get(base(t), 0.0) for t in mine], dtype=torch.float64)
            self.score = torch.log((q / len(ps)).clamp_min(1e-30)).float()
        if self.offered is not None:
            mine = str(H.view_action_texts()).split("\n")
            keep = torch.tensor([base(t) in self.offered for t in mine])
            if not bool(keep.any()):
                raise NoMoveOffered(f"fair play: no move of the dealt world is on the player's list (hidden {hidden_now}, state "
                                    f"{H.state_name()}; dealt: {mine}; offered: {sorted(self.offered)})")
            self.score = self.score.masked_fill(~keep, float("-inf"))
        self.keep = None if self.offered is None else keep
        self.p = torch.softmax(self.score, -1)
        return o, self.score.unsqueeze(0), torch.tensor([sum(vs) / len(vs)])

    def close(self, a):
        """Back to the real game, and the index there of the same move as a (an index in sample 1's list), or None for no move. The same
        text if the real game offers it; else the same play in the form it offers: a lead that doesn't change the score there is the plain
        play, and a plain play (cards in hand order) is the one led by its first scoring card, which scores in the same order."""
        H = self.sim.H
        text = str(H.action_desc(a + 1)) if a is not None else None
        H.undeal()
        H.view_actions()
        if text is None:
            return None
        if not self.hidden:
            if str(H.action_desc(a + 1)) != text:
                raise RuntimeError(f"fair play: move {text} of the dealt world isn't the same move in the real game")
            return a
        real = str(H.view_action_texts()).split("\n")
        if text in real:
            return real.index(text)
        b = base(text)
        if b in real:
            return real.index(b)
        led = [(int(t.rsplit(" ", 1)[1]), i) for i, t in enumerate(real) if t != base(t) and base(t) == b and t.rsplit(" ", 1)[1].isdigit()]
        if not led:
            raise RuntimeError(f"fair play: move {text} has no form in the real game")
        return min(led)[1]

    def real_bases(self):
        """The base forms of the moves the real game offers now (the player's list). The judge sends them with the decision (train/agent_main.py
        RemoteSim.real_bases); in process, env.lua's list of the real game, read before any world is dealt."""
        own = getattr(self.sim, "real_bases", None)
        if own is not None:
            return own()
        H = self.sim.H
        n = int(H.view_actions())
        return {base(t) for t in str(H.view_action_texts()).split("\n")} if n else set()

    def abandon(self):
        """Back to the real game after an error in the decision."""
        while self.sim.H.dealt:
            self.sim.H.undeal()

    def __call__(self, o):
        if o is self.o:
            return int(self.score.argmax())
        return super().__call__(o)

    def probs(self, o):
        if o is self.o:
            return [float(x) for x in self.p]
        return super().probs(o)

    def ranked(self, o):
        if o is self.o:
            order = [int(i) for i in torch.argsort(self.score, descending=True)]
            return order if self.keep is None else [i for i in order if bool(self.keep[i])]
        return super().ranked(o)


def play_games(sim, model, reward_fn, rng, args, wid, msg, crash_at):
        # mode: "train" (sampled, steps kept for PPO), "eval" (sampled with a fixed RNG per seed, so
        # scores are comparable between rounds), "greedy" (most likely action; can loop forever
        # on free actions like dragging jokers, so it is a diagnostic only).
        state, seeds, mode, it, gen = msg
        if mode == "replay":
            return replay_games(sim, reward_fn, args, seeds)
        greedy = mode == "greedy"
        if getattr(sim, "phi_loaded", False):
            # v4: phi_build only feeds training's shaping; evals and tests read only the offer values
            sim.build_phi = mode == "train" and bool(getattr(args, "build_shaping", 0))
        if it in crash_at and gen == 0 and wid == 0 and mode == "train":
            raise RuntimeError(f"injected worker crash at iteration {it}")
        model.load_state_dict(state)
        trng = random.Random(f"{args.seed}-{wid}-{it}")      # reproducible sampling per worker+iteration
        pin_id0 = pin_vocab_id(sim.vocab, args.pin_hand)
        if args.moe:
            hand_ids = [pin_vocab_id(sim.vocab, h) for h in EXPERT_HANDS]
            base = model.base_rate.numpy().astype(np.float64)
            rates = [moe_pin_rate(h, args) * float(model.pin_scale[i]) for i, h in enumerate(EXPERT_HANDS)]
            # The early model's own pin (--moe-early-pin): its hand or any higher one, fading by the run's games.
            early_ids, early_rate = early_pin(sim.vocab, args)
            early_rate *= float(model.early_pin_scale[0])
            min_plays = np.array([moe_min_plays(h, args) for h in EXPERT_HANDS], dtype=np.float64)
        episodes = []
        for seed in seeds:
            start = seed if isinstance(seed, dict) else None      # v4 curriculum start (see curriculum_entry)
            seed = start["seed"] if start else (seed or rand_seed(rng))
            # A save's play names the agent's own randomness by the attempt and the run's number (args.agent_run, tools/play_save.py), never
            # the seed (finding A4 of the fairness audit); other evals keep the seed's name, as their results were measured with it.
            agent = getattr(args, "agent_run", None)
            fair = bool(getattr(args, "fair", False)) and mode == "eval"
            srng = random.Random(f"eval-{agent or seed}") if mode == "eval" else trng
            # The pin's own coin, apart from the sampling RNG, so pinning doesn't shift eval sampling.
            prng = random.Random(f"pin-eval-{seed}" if mode == "eval" else f"pin-{args.seed}-{wid}-{it}-{seed}")
            pin_id, pin_rate = pin_id0, args.pin_rate
            if args.moe and early_ids:
                pin_id, pin_rate = early_ids, early_rate
            pst = new_pin_stats() if pin_id is not None else None
            early_pst = pst if args.moe else None
            member, routed, counts, handoff_at, rule_k = 0, None, np.zeros(len(EXPERT_HANDS)), None, None
            late, late_plays = np.zeros(len(EXPERT_HANDS)), 0     # plays after the handoff, by hand
            if start:
                back, stake, challenge = start["back"], start["stake"], start.get("challenge")
            else:
                back, stake, challenge = game_config(seed, args)
            o = sim.reset(seed, back, stake, challenge)
            t_replay, cur_info = 0.0, None
            if start:
                tr = time.time()
                o = sim.fast_forward(start["acts"], start["desc"], start.get("until_ante"))
                t_replay = time.time() - tr
                if o is None:
                    raise RuntimeError(f"curriculum start {start['from']} {seed} ante {start['ante']} did not replay")
                cur_info = {"ante": start["ante"], "from": start["from"], "start_step": sim.steps}
            shop_at = {}            # first shop of each curriculum ante: where this game could start others
            if pst is not None:
                apply_pin(o, pin_id, pin_rate, prng, pst)
            steps, done, tail, reached, disc, members = [], False, [], False, [], []
            stuck = None
            chooser = getattr(args, "chooser", None) if mode == "eval" else None     # rehearse.py: the final jokers
            if chooser is not None:
                chooser.start(agent or f"{seed}-{back}-{stake}")
            t_model = t_sim = 0.0
            if fair:
                assert not args.moe and sim.fair, "fair play: the sim must be fair (sim.fair) and the model not a mixture"
                view = {"decisions": 0, "sampled": 0, "samples": 0, "seconds": 0.0}
            while not done and sim.steps < args.max_steps:
                tm = time.time()
                if fair:
                    # the decision is made in worlds dealt from the player view (Decision); the real game is back before the move is played
                    dec = Decision(sim, model, args, f"view-{agent}-{sim.steps}", getattr(args, "view_samples", 1))
                    try:
                        o, logits_f, v_f = dec.open()
                    except BaseException:
                        dec.abandon()
                        raise
                    view["decisions"] += 1
                    view["sampled"] += dec.k > 1
                    view["samples"] += dec.k
                    view["seconds"] += time.time() - tm
                if args.moe:
                    o["member"] = member
                elif getattr(args, "phase_split", False):
                    st_now = sim.H.state_name()
                    o["member"] = phase_member(st_now)     # v4: table or shop network
                    members.append(o["member"])
                    a_now = sim.progress["ante"]
                    if mode == "train" and st_now == "SHOP" and a_now in CURRICULUM_ANTES and a_now not in shop_at:
                        shop_at[a_now] = sim.steps
                if len(o["act"]) == 0:
                    # the harness's open fault: env.lua offers no move (docs/hypotheses-v7.md 2026-12-04). With
                    # stuck_ends (training, tools/play_save.py) the run ends here, kept with its moves so far and
                    # the game's state; otherwise the same record goes up with the error.
                    if fair:
                        dec.close(None)
                    stuck = {"seed": seed, "back": back, "stake": stake, "challenge": challenge, "mode": mode,
                             "iteration": it, "state": sim.env.stuck_report(), "acts": list(sim.route),
                             "desc": list(sim.desc)}
                    if not getattr(args, "stuck_ends", False):
                        raise NoLegalMove(stuck)
                    break
                if fair:
                    logits, v = logits_f, v_f
                else:
                    with torch.no_grad():
                        logits, v = model(*collate([o]))
                t_model += time.time() - tm
                if mode == "eval" and getattr(args, "survive", 0) and sim.H.state_name() == "SELECTING_HAND":
                    # test G: the game's rule (a blind not beaten ends the run) as a filter on plays
                    ok = [f == "1" for f in str(sim.H.survive_flags()).split()]
                    if len(ok) != logits.shape[-1]:
                        raise RuntimeError(f"survive: {len(ok)} flags for {logits.shape[-1]} moves")
                    if not all(ok):
                        before = int(logits[0].argmax())
                        logits = logits.clone()
                        logits[0][torch.tensor([not x for x in ok])] = float("-inf")
                        SURVIVE["filtered"] += 1
                        SURVIVE["changed"] += int(not ok[before])
                if mode == "eval" and getattr(args, "shun_stickers", 0):
                    # test X: never buy or pick a joker with a Perishable or Rental sticker
                    ok = [f == "1" for f in str(sim.H.sticker_flags()).split()]
                    if len(ok) != logits.shape[-1]:
                        raise RuntimeError(f"shun_stickers: {len(ok)} flags for {logits.shape[-1]} moves")
                    if any(ok) and not all(ok):
                        before = int(logits[0].argmax())
                        logits = logits.clone()
                        logits[0][torch.tensor([not x for x in ok])] = float("-inf")
                        STICKERS["filtered"] += 1
                        STICKERS["changed"] += int(not ok[before])
                if mode == "eval" and getattr(args, "no_skip", 0):
                    # skip test (docs/hypotheses-v6.md 2026-11-23): never skip a blind (action type 4, encode.lua ACTION)
                    ok = [int(r[0]) != 4 for r in o["act"]]
                    if any(ok) and not all(ok):
                        before = int(logits[0].argmax())
                        logits = logits.clone()
                        logits[0][torch.tensor([not x for x in ok])] = float("-inf")
                        NOSKIP["filtered"] += 1
                        NOSKIP["changed"] += int(not ok[before])
                temp = getattr(args, "eval_temp", 1.0) if mode == "eval" else 1.0
                # eval temperature 0 = the most likely move (M1, docs/hypotheses-v6.md 2026-11-20); its probabilities
                # stay the policy's own, so logp is still the move's log-probability at temperature 1
                p = torch.softmax(logits[0] / temp if temp not in (0.0, 1.0) else logits[0], -1).numpy().astype(np.float64)
                if not np.isfinite(p).all():
                    raise FloatingPointError("non-finite action probabilities")
                if greedy or (mode == "eval" and temp == 0.0):
                    a = int(p.argmax())
                    logp = float(math.log(max(p[a], 1e-30)))
                elif mode == "train" and args.explore_hands > 0:
                    a, logp = explore_sample(p, o["act"], args.explore_hands, srng, o.get("allow"))
                else:
                    a = int(np.searchsorted(np.cumsum(p), srng.random() * p.sum()))
                    a = min(a, len(p) - 1)
                    logp = float(math.log(max(p[a], 1e-30)))
                if chooser is not None:
                    try:
                        a = chooser.choose(sim, dec if fair else Policy(sim, model, args), o, a)
                    except BaseException:
                        if fair:
                            dec.abandon()
                        raise
                    logp = float(math.log(max(p[a], 1e-30)))
                played = dec.close(a) if fair else a        # fair play: the same move in the real game's list
                if mode != "train" and sim.steps >= args.max_steps - 30:
                    tail.append((sim.H.state_name(), int(o["act"][a][0]), int(o["act"][a][1]),
                                 int(o["act"][a][2]), round(float(p[a]), 4), len(p)))
                ts = time.time()
                prev, cur, done = sim.step(played)
                if args.stop_ante and not done and cur["ante"] >= args.stop_ante \
                        and cur["bosses_beaten"] >= args.stop_ante - 1:
                    done, reached = True, True        # early-game model: its run ends here (see --stop-ante)
                g_t, l_t = step_discount(prev, cur, args)
                r = reward_fn(prev, cur) + args.shaping * shaping(prev, cur, g_t) \
                    + getattr(args, "build_shaping", 0) * build_shaping(prev, cur, g_t) + unlock_terms(prev, cur, g_t, args)
                steps.append((o, a, logp, float(v[0]), r, reward_fn(prev, cur)))
                disc.append((g_t, l_t, int(o["act"][a][0]) in (PLAY, DISCARD)))   # 3rd: a hand (v4b's hand clock)
                if pst is not None:
                    count_pin_move(o, a, pin_id, pst)
                if args.moe and handoff_at is not None and o["act"][a][0] == PLAY:
                    late_plays += 1
                    for k2, hid in enumerate(hand_ids):
                        late[k2] += int(o["act"][a][HAND_COL] == hid)
                if args.moe and member == 0 and handoff_at is None:
                    row = o["act"][a]
                    if row[0] == PLAY:
                        for k, hid in enumerate(hand_ids):
                            counts[k] += int(row[HAND_COL] == hid)
                    if not done and cur["ante"] >= args.moe_handoff and cur["bosses_beaten"] >= args.moe_handoff - 1:
                        # Handoff (the boss before --moe-handoff beaten): the expert for the hand this
                        # run leaned on most, relative to how often the early model plays it; in
                        # training games, --moe-random of them go to an expert picked at random.
                        # A hand with a minimum (--moe-min-plays) needs that many plays to be chosen.
                        score = np.where(counts >= min_plays, (counts + 1.0) / (base + 1.0), -np.inf)
                        rule_k = int(np.argmax(score))
                        force = getattr(args, "moe_force", None)
                        if force == -1:
                            # no handoff: the early head plays on (analysis control); handoff_at marks
                            # where the handoff would have been
                            handoff_at, routed = sim.steps, "none"
                        elif force is not None:
                            # analysis/paired_experts.py: every expert from the same handoff state
                            k, routed = int(force), "forced"
                        elif mode == "train" and prng.random() < args.moe_random:
                            k, routed = min(int(prng.random() * len(EXPERT_HANDS)), len(EXPERT_HANDS) - 1), "random"
                        else:
                            k, routed = rule_k, "rule"
                        if force != -1:
                            member, handoff_at = 1 + k, sim.steps
                            pin_id, pin_rate, pst = hand_ids[k], rates[k], new_pin_stats()
                        ro = getattr(args, "moe_rollout", 0)
                        if ro and mode == "eval":
                            # another play-out from the same handoff state: same moves up to here, its
                            # own sampling after (each rollout shares its RNG across experts)
                            srng = random.Random(f"eval-{seed}-rollout{ro}")
                if done and chooser is not None and hasattr(chooser, "after_win") and sim.H.game_won \
                        and not sim.H.endless_entered and chooser.after_win(sim, Policy(sim, model, args)):
                    sim.go_endless()        # the win screen's Endless Mode, chosen at the win (unlock_search.py)
                    done = False
                if not done and not fair:           # fair play observes at the next decision, in a dealt world
                    o = sim.observe()
                    if pst is not None:
                        apply_pin(o, pin_id, pin_rate, prng, pst)
                t_sim += time.time() - ts
            ep = {"seed": seed, "back": back, "stake": stake, "challenge": challenge,
                  "steps": steps if mode == "train" else None, "n": sim.steps,
                  "disc": disc if mode == "train" else None,
                  "progress": sim.progress, "capped": not done, "stuck": stuck, "tail": tail if not done else None,
                  "return": sum(s[5] for s in steps),
                  # the exact game: seed + every action (index into the legal list, and as text)
                  "acts": list(sim.route), "desc": list(sim.desc), "final": sim.final_hash(), "verified": None,
                  "t_model": t_model, "t_sim": t_sim, "members": members if getattr(args, "phase_split", False) else None,
                  "curriculum": cur_info, "t_replay": t_replay, "shop_at": shop_at, "pin": pst if pst is not early_pst else None, "reached": reached,
                  "moe": ({"expert": EXPERT_HANDS[member - 1] if member else None, "routed": routed,
                           "rule_choice": EXPERT_HANDS[rule_k] if rule_k is not None else None,
                           "late_counts": late.tolist(), "late_plays": late_plays,
                           "early_counts": counts.tolist(), "handoff_step": handoff_at,
                  "early_pin": early_pst} if args.moe else None)}
            if fair:
                # decisions made, those with something hidden (several worlds dealt), worlds dealt, and the seconds the view took (dealing,
                # observing, the model on every world)
                ep["view"] = dict(view, seconds=round(view["seconds"], 3), odd=int(sim.H.view_mem.odd))
            if ep["progress"]["won"] or ep["progress"].get("near_win"):
                ep["jokers_held"] = str(sim.H.view_jokers()).split()      # before the replay check resets the sim
                if getattr(args, "verify_wins", True):     # off when playing a save: a replay would count twice
                    ep["verified"] = verify_route(sim, args, ep)
            episodes.append(ep)
        return episodes


def verify_route(sim, args, ep):
    """Plays a won game again from its saved seed and actions; True only if every step is the same
    move and the game ends in the same state. (The game is deterministic, so this must hold.)"""
    prog, n, final, problems = sim.replay(ep["seed"], ep["back"], ep["stake"], ep["acts"], ep["desc"], ep["challenge"])
    return not problems and n == ep["n"] and final == ep["final"] and prog == ep["progress"]


def replay_games(sim, reward_fn, args, routes):
    """Self-imitation: replays saved games into training data (observation, action, reward per step).
    Saved routes are exact, so this regenerates the very states the bot saw when it played them.
    As play_games does in training (docs/hypotheses-v7.md, 2026-12-20, v7xs-jokerless): each observation carries the
    network its state names (--phase-split), and phi_build is on exactly when --build-shaping is, whatever round the
    worker played last, so a replayed game earns the rewards it earned when it was played."""
    out = []
    split = getattr(args, "phase_split", False)
    if getattr(sim, "phi_loaded", False):
        sim.build_phi = bool(getattr(args, "build_shaping", 0))
    for r in routes:
        o = sim.reset(r["seed"], *game_config(r["seed"], args))
        steps, done, bad, gam = [], False, None, []
        for k, a in enumerate(r["acts"]):
            if done or a >= len(o["act"]) or sim.H.action_desc(a + 1) != r["desc"][k]:
                bad = f"step {k} differs from the saved game"
                break
            if split:
                o["member"] = phase_member(sim.H.state_name())
            prev, cur, done = sim.step(a)
            g_t = step_discount(prev, cur, args)[0]
            steps.append((o, a, reward_fn(prev, cur) + args.shaping * shaping(prev, cur, g_t)
                          + getattr(args, "build_shaping", 0) * build_shaping(prev, cur, g_t)
                          + unlock_terms(prev, cur, g_t, args)))
            gam.append(g_t)
            if not done:
                o = sim.observe()
        if bad is None and sim.final_hash() != r["final"]:
            bad = "final state differs from the saved game"
        out.append({"key": r["key"], "steps": None if bad else steps, "gammas": None if bad else gam, "problem": bad})
    return out
