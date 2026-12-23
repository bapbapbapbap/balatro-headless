"""How a run begins: which settings go together, and the weights it starts from (random, --resume, --warm-start,
--init-weights or --moe)."""
import os

import torch

from model import warm_start_state
from moe import describe_moe, enc_compatible, load_moe, load_weights_into
from ppo import parse_schedule

# what a checkpoint must share with the run that loads it, and what one too old to say so was
ARCH = ("d", "layers", "heads", "enc", "actions", "moe", "phase_split", "offer_values", "play_values", "sticker_input")
OLD = {"enc": 1, "actions": "subsets", "moe": False, "phase_split": False, "offer_values": False, "play_values": False,
       "sticker_input": False}


def arch(args):
    return {k: getattr(args, k) if k in ("d", "layers", "heads", "enc", "actions") else bool(getattr(args, k)) for k in ARCH}


def check_settings(args):
    """Settings that need or exclude each other."""
    if args.moe:
        assert not (args.stop_ante or args.bc or args.sil_buffer or args.pin_hand or args.init_weights), \
            "--moe runs whole games with its own pins; --stop-ante, --bc, --sil-buffer, --pin-hand and --init-weights are off"
    assert args.lam_hand == 1.0 or args.phase_split, "--lam-hand is model v4b's: it needs --phase-split"
    assert not (args.curriculum or args.offer_values or args.build_shaping) or args.phase_split, \
        "--curriculum, --offer-values and --build-shaping are model v4's: they need --phase-split"
    assert args.reward != "save" or (args.sticker_input and args.win_boxes), "--reward save needs --sticker-input and --win-boxes"
    assert args.critic_scale == 1 or args.warm_start or args.resume, "--critic-scale changes a warm start's critics"
    assert not args.critic_fit or args.phase_split, "--critic-fit judges the phase split's two critics"
    assert not args.play_values or args.offer_values, "--play-values (model v5) comes after the offer value: it needs --offer-values"
    assert not args.imitate or args.phase_split, "--imitate is model v6's: it trains v5's phase-split networks"
    assert not args.imitate_only or args.imitate, "--imitate-only needs --imitate"
    if args.phase_split:
        # --sil-buffer is allowed since v7xs-jokerless (docs/hypotheses-v7.md, 2026-12-20): replay_games now routes each
        # replayed decision to its network, as play_games does (tests/sil_phase_check.py)
        assert not (args.moe or args.stop_ante or args.bc or args.pin_hand or args.init_weights), \
            "--phase-split (v4) trains two networks from random weights on whole games; --moe, --stop-ante, --bc, " \
            "--pin-hand and --init-weights are off"
        parse_schedule(args.shop_ent or args.ent)


def resume(args, model, opt, vocab, device, alert):
    """Goes on from a checkpoint, optimizer included. Returns it."""
    ck = torch.load(args.resume, map_location=device, weights_only=False)
    assert ck["vocab"] == vocab, "checkpoint vocabulary differs from this game"
    saved = ck.get("arch", {})
    for k, v in arch(args).items():
        have = saved.get(k, OLD.get(k))
        if k == "actions" and (have, v) == ("ordered", "ordered-capped"):
            # Same model and moves; only long chains of joker drags stop being offered.
            alert("continuing an 'ordered' checkpoint with 'ordered-capped' actions (joker-drag cap on)")
            continue
        assert have == v, f"checkpoint was trained with {k}={have}, this run has {k}={v}"
    model.load_state_dict(ck["model"]); opt.load_state_dict(ck["opt"])
    if args.reset_lr:
        for g in opt.param_groups:
            g["lr"] = args.lr
    return ck


def scale_critics(model, scale):
    """Multiplies what every value head says by `scale` (its last layer; value heads only, so the policy is as it was)."""
    import re
    from ppo import value_param
    heads = {}
    for name, p in model.named_parameters():
        if value_param(name):
            head, layer = re.match(r"(.*?value)\.(\d+)\.", name).groups()
            heads.setdefault(head, {}).setdefault(int(layer), []).append(p)
    with torch.no_grad():
        for layers in heads.values():
            for p in layers[max(layers)]:
                p.mul_(scale)


def warm_start(args, model, vocab, device, alert):
    """model v5 (docs/hypotheses-v5.md): v4b's weights, a fresh optimizer, round 0, this run's own evals.
    Ported from model v4c's warm start (branch v4c, commit 96703f9); v5's new weights are play values' columns."""
    ck = torch.load(args.warm_start, map_location=device, weights_only=False)
    assert ck["vocab"] == vocab, "checkpoint vocabulary differs from this game"
    saved, now = ck.get("arch", {}), arch(args)
    for k in ("d", "layers", "heads", "enc", "actions", "phase_split", "offer_values"):
        assert saved.get(k) == now[k], f"warm-start checkpoint has {k}={saved.get(k)}, this run has {k}={now[k]}"
    model.load_state_dict(warm_start_state(ck["model"], model.state_dict()))
    scale_critics(model, args.critic_scale)
    alert(f"warm start from {args.warm_start} (its round {ck.get('iteration')}, its best eval "
          f"{ck.get('best_eval', -1):.2f} blinds/game): fresh optimizer, round 0"
          + ("; play-value weights start at 0" if args.play_values and not saved.get("play_values") else "")
          + ("; sticker-input weights start at 0" if args.sticker_input and not saved.get("sticker_input") else "")
          + (f"; the critics' values times {args.critic_scale}" if args.critic_scale != 1 else ""))


def init_weights(args, model, vocab, device):
    w = torch.load(args.init_weights, map_location=device, weights_only=True)
    saved = w.get("arch", {})
    for k, v in (("d", args.d), ("layers", args.layers), ("heads", args.heads)):
        assert saved.get(k) == v, f"weights file has {k}={saved.get(k)}, this run has {k}={v}"
    assert enc_compatible(saved.get("enc"), args.enc), f"weights file has enc={saved.get('enc')}, this run has enc={args.enc}"
    have = saved.get("actions")
    assert have == args.actions or (have, args.actions) == ("ordered", "ordered-capped"), \
        f"weights file has actions={have}, this run has actions={args.actions}"
    load_weights_into(model, w["state_dict"], w["vocab"], vocab)
    print(f"starting from weights {os.path.basename(args.init_weights)} (model {w.get('model_version')}), "
          f"fresh optimizer, round 0", flush=True)


def load_start(args, model, opt, vocab, device, alert):
    """Puts the run's starting weights in the model. Returns the checkpoint it resumes, or None."""
    if args.resume:
        return resume(args, model, opt, vocab, device, alert)
    if args.warm_start:
        warm_start(args, model, vocab, device, alert)
    elif args.init_weights:
        init_weights(args, model, vocab, device)
    elif args.moe:
        print(describe_moe(args, load_moe(model, args, vocab, device)), flush=True)
    return None
