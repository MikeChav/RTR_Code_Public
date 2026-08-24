import itertools
from typing import List
import re
import collections

def powerset(iterable):
    s = list(iterable)
    return itertools.chain.from_iterable(itertools.combinations(s, r) for r in range(len(s) + 1))

class Control:
    def __init__(self, control_name):
        self.control_name = control_name

    def mask(votes: List[int], candidates: List[int], use_ballots: bool) -> List[int]:
        if use_ballots:       
            func = lambda vote: [k for i,k in enumerate(vote) if chr(ord('a')+i) in candidates]
        
        else: 
            func = lambda vote: list(filter(lambda c: c in candidates, vote))

        return list(filter(lambda x: len(x) > 0, map(func, votes)))

class PartitionControl(Control):
    def __init__(self, control_name, use_ballots):
        partition_types = re.compile('([CD]C)-(RPC|P[CV])-(T[EP])-(N?UW)')
        # nonpartition_types = re.compile('(CC|DC)-(UAC|[AD][CV])-(N?UW)') # currently unused

        parts = partition_types.match(control_name)

        if parts is None:
            print("There is an error in your control type \'%s\'" % control_name)
            exit() # otherwise it breaks later stages

        self.item_to_partition = "v" if parts.group(2) == "PV" else "c"
        self.goal = parts.group(1)
        self.type = getattr(PartitionControl, parts.group(1).lower()+"_"+parts.group(2).lower())
        self.TP = parts.group(3) == "TP"
        self.UW = parts.group(4) == "UW"
        self.use_ballots = use_ballots

    def __call__(self, E, C, V):
        return self.perform_control(E, C, V)

    def subelection(self, election_system, votes, candidates, multiwinner = None):
        if multiwinner is None:
            multiwinner = self.TP
        w = election_system(Control.mask(votes, candidates, self.use_ballots), candidates)
        return w if multiwinner or len(w) <= 1 else []

    def finalround(self, election_system, votes, candidates):
        return self.subelection(election_system, votes, candidates, self.UW == False)

    def cc_pv(self, election_system, candidates, votes, subset1):
        '''Computes E_{CC-PV-X-Y}'''
        w1 = self.subelection(election_system, subset1, candidates)
        subset2 = votes.copy()
        for v in subset1:
            subset2.remove(v)
        w2 = self.subelection(election_system, subset2, candidates)
        return self.finalround(election_system, votes, set(w1) | set(w2))


    def cc_rpc(self, election_system, candidates, votes, subset1):
        '''Computes E_{CC-RPC-X-Y}'''
        w1 = self.subelection(election_system, votes, subset1)
        w2 = self.subelection(election_system, votes, set(candidates) - set(subset1))
        return self.finalround(election_system, votes, set(w1) | set(w2))


    def cc_pc(self, election_system, candidates, votes, subset1):
        '''Computes E_{CC-PC-X-Y}'''
        w1 = self.subelection(election_system, votes, subset1)
        return self.finalround(election_system, votes, set(w1) | set(candidates) - set(subset1))


    def dc_rpc(self, election_system, candidates, votes, subset1):
        '''Computes E_{DC-RPC-X-Y}'''
        w1 = self.subelection(election_system, votes, subset1)
        w2 = self.subelection(election_system, votes, set(candidates) - set(subset1))
        return self.finalround(election_system, votes, set(w1) | set(w2))


    def dc_pc(self, election_system, candidates, votes, subset1):
        '''Computes E_{DC-PC-X-Y}'''
        w1 = self.subelection(election_system, votes, subset1)
        return self.finalround(election_system, votes, set(w1) | set(candidates) - set(subset1))


    def dc_pv(self, election_system, candidates, votes, subset1):
        '''Computes E_{DC-PV-X-Y}'''
        w1 = self.subelection(election_system, subset1, candidates)
        subset2 = votes.copy()
        for v in subset1:
            subset2.remove(v)
        w2 = self.subelection(election_system, subset2, candidates)
        return self.finalround(election_system, votes, set(w1) | set(w2))
 

    def perform_control(self, election_system, candidates, votes):
        overall = collections.defaultdict(list)
        for subset1 in powerset(votes if self.item_to_partition == "v" else candidates):
            current_winners = self.type(self, election_system, candidates, votes, subset1)
            candidates_of_interest = current_winners if self.goal == "CC" else [c for c in candidates if c not in current_winners]
            for c in candidates_of_interest:
                if subset1 not in overall[c]:
                    overall[c].append(subset1)
        return overall