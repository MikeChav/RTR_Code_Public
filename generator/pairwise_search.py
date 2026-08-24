"""
Extends the candidate-partition searcher (PC/RPC) to ALSO support voter partition (PV) for Schulze / Copeland / Llull.
"""

import json
import random
import time
from typing import Dict, Any, List, Tuple, Optional

CONFIG: Dict[str, Any] = {
    'rule': 'schulze',                
    'schulze_strength': 'margin',      # 'margin' or 'winning_votes'

    'left': 'CC-RPC-TP-UW',
    'right': 'CC-PC-TP-NUW',

    # --- random instance sampling ---
    # sample_mode='wmg' -> sample a weighted majority graph (WMG) then convert to a profile
    # sample_mode='profile' -> directly sample n random linear orders
    'sample_mode': 'wmg',
    'n_voters': 35,                    # used only if sample_mode='profile'

    'm_min': 11,
    'm_max': 15,
    'rounds_per_m': 1000,

    'seed': time.time_ns(),

    # WMG sampling parameters (sample_mode='wmg')
    'weight_max': 7,
    'p_tie': 0.05,
    'odd_weights': False,              # MUST be False for WMG->profile conversion

    # RPC dedup (candidate partitions only)
    'rpc_dedup_complements': True,

    # PV enumeration strategy
    'pv_exhaustive_n_max': 18,          # exhaustive 2^n only up to this n
    'pv_random_partitions': 20000,      # if n > pv_exhaustive_n_max

    # optional logging
    'save_jsonl': None,

    'print_metadata_dict': True,
    'print_profile_witness': True,
}

# -----------------------
# Utilities / names
# -----------------------

def idx_to_name(i: int) -> str:
    s = ''
    while True:
        s = chr(ord('a') + (i % 26)) + s
        i = i // 26 - 1
        if i < 0:
            break
    return s

def mask_to_names(mask: int, m: int) -> List[str]:
    return [idx_to_name(i) for i in range(m) if (mask >> i) & 1]

def print_profile_witness_double_quotes(m: int, V: List[List[str]]) -> None:
    print(f'({m},')
    print(' [')
    for i, vote in enumerate(V):
        comma = ',' if i < len(V) - 1 else ''
        print('  ' + json.dumps(vote, ensure_ascii=False) + comma)
    print(' ])')

# -----------------------
# Sampling
# -----------------------

def sample_margin_matrix(m: int, weight_max: int, p_tie: float, even: bool, rng: random.Random) -> List[List[int]]:
    M = [[0] * m for _ in range(m)]
    step = 2 if even else 1
    for i in range(m):
        for j in range(i + 1, m):
            if rng.random() < p_tie:
                w = 0
            else:
                mag = step * rng.randint(1, weight_max)
                w = mag if rng.random() < 0.5 else -mag
            M[i][j] = w
            M[j][i] = -w
    return M

def _pair_only_block(i: int, j: int, labels: List[str], rng: random.Random) -> Tuple[List[str], List[str]]:
    m = len(labels)
    others = [k for k in range(m) if k != i and k != j]
    rng.shuffle(others)
    v1 = [i, j] + others
    v2 = list(reversed(others)) + [i, j]
    return [labels[x] for x in v1], [labels[x] for x in v2]

def margins_to_profile(M: List[List[int]], labels: List[str], seed: int) -> List[List[str]]:
    """Convert an EVEN-margin WMG into an explicit profile using McGarvey-style 2-vote gadgets."""
    m = len(M)
    rng = random.Random(seed)
    V: List[List[str]] = []

    for i in range(m):
        for j in range(i + 1, m):
            w = M[i][j]
            if w == 0:
                continue
            if (w % 2) != 0:
                raise ValueError(f'Odd margin detected at M[{i}][{j}]={w}. Set CONFIG["odd_weights"]=False.')
            reps = abs(w) // 2
            if reps == 0:
                continue
            a, b = (i, j) if w > 0 else (j, i)
            for _ in range(reps):
                v1, v2 = _pair_only_block(a, b, labels, rng)
                V.append(v1)
                V.append(v2)

    rng.shuffle(V)
    return V

def sample_profile(m: int, n: int, rng: random.Random) -> List[List[str]]:
    labels = [idx_to_name(i) for i in range(m)]
    V: List[List[str]] = []
    for _ in range(n):
        v = labels[:]
        rng.shuffle(v)
        V.append(v)
    return V

# -----------------------
# Voting rules (winner set as bitmask)
# -----------------------

def get_rule_alpha(rule: str) -> float:
    rule = rule.lower()
    if rule in ('copeland'):
        return 0.5
    if rule in ('llull'):
        return 1.0
    raise ValueError(f'Unsupported rule: {rule}')

def build_copeland_winners_mask(M: List[List[int]], alpha: float):
    m = len(M)
    win_mask = [0] * m
    tie_mask = [0] * m

    for i in range(m):
        wm = 0
        tm = 0
        row = M[i]
        for j in range(m):
            if i == j:
                continue
            if row[j] > 0:
                wm |= (1 << j)
            elif row[j] == 0:
                tm |= (1 << j)
        win_mask[i] = wm
        tie_mask[i] = tm

    if alpha == 0.5:
        tie_mult = 1
        float_mode = False
    elif alpha == 1.0:
        tie_mult = 2
        float_mode = False
    else:
        float_mode = True
        tie_mult = 0
    
    cache = [-1] * (1 << m)
    cache[0] = 0

    def winners_mask(Smask: int) -> int:
        res = cache[Smask]
        if res != -1:
            return res
            
        if Smask == 0:
            return 0
        best = None
        W = 0

        s = Smask
        while s:
            lsb = s & -s
            i = (lsb.bit_length() - 1)
            s ^= lsb

            wins = (win_mask[i] & Smask).bit_count()
            ties = (tie_mask[i] & Smask).bit_count()

            if float_mode:
                score = wins + alpha * ties
            else:
                score = 2 * wins + tie_mult * ties

            if best is None or score > best:
                best = score
                W = (1 << i)
            elif score == best:
                W |= (1 << i)
                
        cache[Smask] = W
        return W

    return winners_mask

def build_schulze_winners_mask(M: List[List[int]], strength: str = 'margin'):
    strength = strength.lower()
    if strength not in ('margin',):
        raise ValueError('This script currently supports schulze_strength="margin" only.')

    m = len(M)
    cache = [-1] * (1 << m)
    cache[0] = 0

    def edge_strength(i: int, j: int) -> int:
        w = M[i][j]
        return w if w > 0 else 0

    def winners_mask(Smask: int) -> int:
        res = cache[Smask]
        if res != -1:
            return res
        if Smask == 0:
            cache[Smask] = 0
            return 0
        if (Smask & (Smask - 1)) == 0:
            cache[Smask] = Smask
            return Smask

        idxs = [i for i in range(m) if (Smask >> i) & 1]
        k = len(idxs)

        p = [[0] * k for _ in range(k)]
        for a in range(k):
            ia = idxs[a]
            for b in range(k):
                if a == b:
                    continue
                ib = idxs[b]
                p[a][b] = edge_strength(ia, ib)

        # Floyd–Warshall with max-min semiring
        for t in range(k):
            for a in range(k):
                if a == t:
                    continue
                pat = p[a][t]
                if pat == 0:
                    continue
                for b in range(k):
                    if b == t or b == a:
                        continue
                    via = pat if pat < p[t][b] else p[t][b]
                    if via > p[a][b]:
                        p[a][b] = via

        W = 0
        for a in range(k):
            beaten = False
            for b in range(k):
                if a == b:
                    continue
                if p[b][a] > p[a][b]:
                    beaten = True
                    break
            if not beaten:
                W |= (1 << idxs[a])

        cache[Smask] = W
        return W

    return winners_mask

# -----------------------
# Profile -> margins (for PV)
# -----------------------

def profile_to_margin_matrix(V: List[List[str]], m: int) -> List[List[int]]:
    labels = [idx_to_name(i) for i in range(m)]
    idx = {c:i for i,c in enumerate(labels)}

    M = [[0]*m for _ in range(m)]
    pos = [0]*m
    for vote in V:
        for r, c in enumerate(vote):
            pos[idx[c]] = r
        for i in range(m):
            pi = pos[i]
            row = M[i]
            for j in range(i+1, m):
                if pi < pos[j]:
                    row[j] += 1
                    M[j][i] -= 1
                else:
                    row[j] -= 1
                    M[j][i] += 1
    return M

# -----------------------
# Control types
# -----------------------

def parse_ct(ct: str) -> Tuple[str, str, str, str]:
    parts = ct.split('-')
    if len(parts) != 4:
        raise ValueError(f'Bad control type: {ct}')
    goal, model, tie, uw = parts
    if goal not in ('CC', 'DC'):
        raise ValueError(f'Bad goal in {ct}')
    if model not in ('PC', 'RPC', 'PV'):
        raise ValueError(f'Only PC/RPC/PV supported; got {model}')
    if tie not in ('TE', 'TP'):
        raise ValueError(f'Bad TE/TP in {ct}')
    if uw not in ('UW', 'NUW'):
        raise ValueError(f'Bad UW/NUW in {ct}')
    return goal, model, tie, uw

def apply_TE_TP(W: int, TP: bool) -> int:
    if TP:
        return W
    return W if W.bit_count() == 1 else 0

def apply_UW_model(W: int, UW: bool) -> int:
    if not UW:
        return W
    return W if W.bit_count() == 1 else 0

# -----------------------
# Candidate partition (PC/RPC)
# -----------------------

def subelection_mask(winners_mask_fn, Smask: int, TP: bool, UW: bool) -> int:
    W = winners_mask_fn(Smask)
    return apply_TE_TP(W, TP)

def finalround_mask(winners_mask_fn, Smask: int, UW: bool) -> int:
    return apply_UW_model(winners_mask_fn(Smask), UW)

def outcome_mask_candidates(winners_mask_fn, m: int, ct: str, Smask1: int, rpc_dedup_complements: bool) -> int:
    goal, model, tie, uw = parse_ct(ct)
    TP = (tie == 'TP')
    UW = (uw == 'UW')
    ALL = (1 << m) - 1
    Smask2 = ALL ^ Smask1

    W1 = subelection_mask(winners_mask_fn, Smask1, TP, UW)
    W2 = subelection_mask(winners_mask_fn, Smask2, TP, UW) if model == 'RPC' else 0

    if model == 'PC':
        finalists = W1 | Smask2
        return finalround_mask(winners_mask_fn, finalists, UW)

    if model == "RPC" and rpc_dedup_complements and Smask1 > Smask2:
        return 0

    finalists = W1 | W2
    return finalround_mask(winners_mask_fn, finalists, UW)

def success_sets_all_candidate_partitions(winners_mask_fn, m: int, ct: str, rpc_dedup_complements: bool) -> Tuple[int, List[Optional[int]]]:
    goal, model, _, _ = parse_ct(ct)
    ALL = (1 << m) - 1

    success = 0
    witness: List[Optional[int]] = [None] * m

    for Smask1 in range(1 << m):
        if model == 'RPC' and rpc_dedup_complements:
            Smask2 = ALL ^ Smask1
            if Smask1 > Smask2:
                continue

        W = outcome_mask_candidates(winners_mask_fn, m, ct, Smask1, rpc_dedup_complements)

        newly = (W & (~success)) if goal == 'CC' else ((ALL ^ W) & (~success))
        if newly:
            t = newly
            while t:
                lsb = t & -t
                i = (lsb.bit_length() - 1)
                witness[i] = Smask1
                t ^= lsb
            success |= newly

        if success == ALL:
            break

    return success, witness

# -----------------------
# Voter partition (PV)
# -----------------------

def compute_submargin_for_partition(V: List[List[str]], m: int, mask_v1: int, idx: Dict[str,int]) -> List[List[int]]:
    
    M1 = [[0]*m for _ in range(m)]
    pos = [0]*m

    n = len(V)
    for t in range(n):
        if ((mask_v1 >> t) & 1) == 0:
            continue
        vote = V[t]
        for r, c in enumerate(vote):
            pos[idx[c]] = r
        for i in range(m):
            pi = pos[i]
            row = M1[i]
            for j in range(i+1, m):
                if pi < pos[j]:
                    row[j] += 1
                    M1[j][i] -= 1
                else:
                    row[j] -= 1
                    M1[j][i] += 1
    return M1

def success_sets_all_voter_partitions(rule: str, V: List[List[str]], m: int, ct: str,
                                     exhaustive_n_max: int, random_partitions: int, rng: random.Random) -> Tuple[int, List[Optional[int]]]:
    goal, model, tie, uw = parse_ct(ct)
    if model != 'PV':
        raise ValueError(f'Internal: expected PV; got {model}')
    TP = (tie == 'TP')
    UW = (uw == 'UW')

    ALL = (1 << m) - 1
    n = len(V)
    idx = {idx_to_name(i): i for i in range(m)}
    
    M_total = profile_to_margin_matrix(V, m)

    if rule == 'schulze':
        winners_total = build_schulze_winners_mask(M_total, strength='margin')
    else:
        winners_total = build_copeland_winners_mask(M_total, get_rule_alpha(rule))

    success = 0
    witness: List[Optional[int]] = [None] * m

    def process_partition(mask_v1: int):
        nonlocal success
        mask_v2 = ((1 << n) - 1) ^ mask_v1
        if mask_v1 > mask_v2:
            return

        M1 = compute_submargin_for_partition(V, m, mask_v1, idx)
        M2 = [[M_total[i][j] - M1[i][j] for j in range(m)] for i in range(m)]

        if rule == 'schulze':
            w1 = build_schulze_winners_mask(M1, strength='margin')
            w2 = build_schulze_winners_mask(M2, strength='margin')
        else:
            alpha = get_rule_alpha(rule)
            w1 = build_copeland_winners_mask(M1, alpha)
            w2 = build_copeland_winners_mask(M2, alpha)

        W1 = apply_TE_TP(w1(ALL), TP)
        W2 = apply_TE_TP(w2(ALL), TP)

        finalists = W1 | W2
        Wf = apply_UW_model(winners_total(finalists), UW)

        newly = (Wf & (~success)) if goal == 'CC' else ((ALL ^ Wf) & (~success))
        if newly:
            t = newly
            while t:
                lsb = t & -t
                i = (lsb.bit_length() - 1)
                witness[i] = mask_v1
                t ^= lsb
            success |= newly

    if n <= exhaustive_n_max:
        for mask_v1 in range(1 << n):
            process_partition(mask_v1)
            if success == ALL:
                break
    else:
        for _ in range(random_partitions):
            mask_v1 = 0
            for i in range(n):
                if rng.random() < 0.5:
                    mask_v1 |= (1 << i)
            process_partition(mask_v1)
            if success == ALL:
                break

    return success, witness

# -----------------------
# Main search loop
# -----------------------


def find_first_witness(cfg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """
    Import-friendly API:
    - returns {'V': ..., 'meta': ..., 'rounds': r, 'elapsedTime': ...} if found
    - returns None otherwise
    No printing.
    """
    rule = str(cfg['rule']).lower()

    left_ct = cfg['left']
    right_ct = cfg['right']

    m_min = int(cfg['m_min'])
    m_max = int(cfg['m_max'])
    rounds_per_m = int(cfg['rounds_per_m'])

    seed = int(cfg['seed'])
    rng = random.Random(seed)

    sample_mode = str(cfg.get('sample_mode', 'wmg')).lower()
    n_voters = int(cfg.get('n_voters', 25))

    weight_max = int(cfg.get('weight_max', 7))
    p_tie = float(cfg.get('p_tie', 0.05))
    odd_weights = bool(cfg.get('odd_weights', False))
    rpc_dedup = bool(cfg.get('rpc_dedup_complements', True))
    need_profile = bool(cfg.get('need_profile', False))

    pv_exhaustive_n_max = int(cfg.get('pv_exhaustive_n_max', 18))
    pv_random_partitions = int(cfg.get('pv_random_partitions', 20000))

    if sample_mode == 'wmg' and odd_weights:
        raise ValueError('WMG->profile conversion requires even margins. Set odd_weights=False.')

    t0 = time.process_time()
    
    left_model = parse_ct(left_ct)[1]
    right_model = parse_ct(right_ct)[1]
    need_profile = need_profile or (left_model == 'PV') or (right_model == 'PV')

    for m in range(m_min, m_max + 1):
        for r in range(1, rounds_per_m + 1):
            labels = [idx_to_name(k) for k in range(m)]

            if sample_mode == 'profile':
                V = sample_profile(m, n_voters, rng)
                M = profile_to_margin_matrix(V, m)
            else:
                M = sample_margin_matrix(m, weight_max, p_tie, even=True, rng=rng)
                V = None
                if need_profile:
                    V = margins_to_profile(M, labels, seed ^ (m << 32) ^ r)


            if rule == 'schulze':
                winners_mask_fn = build_schulze_winners_mask(M, strength='margin')
            else:
                winners_mask_fn = build_copeland_winners_mask(M, get_rule_alpha(rule))

            

            if left_model in ('PC', 'RPC'):
                left_success, left_wit = success_sets_all_candidate_partitions(
                    winners_mask_fn, m, left_ct, rpc_dedup
                )
            else:
                left_success, left_wit = success_sets_all_voter_partitions(
                    rule, V, m, left_ct,
                    pv_exhaustive_n_max,
                    pv_random_partitions,
                    rng
                )

            if right_model in ('PC', 'RPC'):
                right_success, _ = success_sets_all_candidate_partitions(
                    winners_mask_fn, m, right_ct, rpc_dedup
                )
            else:
                right_success, _ = success_sets_all_voter_partitions(
                    rule, V, m, right_ct,
                    pv_exhaustive_n_max,
                    pv_random_partitions,
                    rng
                )

            diff = left_success & (~right_success)
            if diff == 0:
                continue

            i = (diff & -diff).bit_length() - 1
            wit = left_wit[i]
            if wit is None:
                continue
                
            if V is None:
                # PC/RPC-only: reconstruct a concrete profile only once, on success
                V = margins_to_profile(M, labels, seed ^ (m << 32) ^ r)

            meta = {
                'rule': cfg['rule'],
                'left': left_ct,
                'right': right_ct,
                'm': m,
                'n': len(V),
                'round': r,
                'seed': seed,
                'witness_candidate': idx_to_name(i),
                'diff_names': mask_to_names(diff, m),
            }

            if left_model == 'PV':
                meta['voter_partition_mask_v1'] = wit
            else:
                meta['candidate_partition_mask_c1'] = wit
                meta['candidate_partition_names_c1'] = mask_to_names(wit, m)
                meta['candidate_partition_names_c2'] = mask_to_names(((1 << m) - 1) ^ wit, m)

            elapsed = time.process_time() - t0
            return {
                'V': V,
                'meta': meta,
                'rounds': r,
                'elapsedTime': elapsed,
            }

    return None

if __name__ == '__main__':
    find_first_witness(CONFIG)
