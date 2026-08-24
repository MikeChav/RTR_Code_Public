import itertools
import random
import sys
import time
import datetime
import json
import argparse
from Control import *
import math

import election_systems


### DO NOT EDIT THESE TWO VARIABLES
USE_RANDOM_SEARCH = True
NUM_ROUNDS = 1000 # usually 1000 is more than enough; increase if needed


def pretty_print(votes):
    print(sorted([" > ".join([v for v in vote]) for vote in votes]))


def search_example(election_system, num_candidates, num_votes, left_type, right_type):
    # Taking a slight departure from SCT's working here
    # In this function, we only take in one left type and one right type, because 
    # it is both easier and cleaner to code
    global NUM_ROUNDS, USE_RANDOM_SEARCH

    # Due to the way Python scopes globals, if you edit the globals here, do some work in spreadsheet interactor
    # and then come back here, the global's value is not reset, so we use locals here
    num_rounds, use_random_search = NUM_ROUNDS, USE_RANDOM_SEARCH

    E = getattr(election_systems, election_system)
    C = [chr(ord('a') + x) for x in range(num_candidates)]
    all_votes = [] # could be different things, depending on the election system
    all_possible_votes = [] # we don't compute it yet, because it might be large

    use_ballots = False

    if re.match('\S*_nrv', election_system):
        name_to_int = {"zero":0, "one":1, "two":2, "three":3, "four":4, "five":5} # easy to add more if needed
        k = name_to_int[election_system.split("_")[0]]
        all_votes = list(itertools.product([i for i in range(k+1)], repeat=num_candidates))
        use_ballots = True
    else:
        all_votes = list(map(list, sorted(itertools.permutations(C))))


    f_left_type = PartitionControl(left_type, use_ballots)
    f_right_type = PartitionControl(right_type, use_ballots)
    num_votes = round(random.uniform(0.25, 0.75) * len(all_votes)) if num_votes is None else num_votes # arbitrary
    len_all_possible_votes = math.comb(len(all_votes) + num_votes + -1, num_votes) # nCk with replacement = (n+k-1)Ck

    if  len_all_possible_votes < num_rounds:
        # not too many votes to look at, so we generate all possible votes and do deterministic search
        all_possible_votes = itertools.combinations_with_replacement(all_votes, num_votes)
        use_random_search = False
        num_rounds = len_all_possible_votes

    for rounds in range(1, num_rounds+1):  
        # if rounds in [5, 10, 50, 100, 250, 750, 1000, 2500, 5000, 7500, 10000, 100000]: # arbitrary
        #     print("round=", rounds, file=sys.stderr)
        V = []
        try:
            V = [random.choice(all_votes) for _ in range(num_votes)] if use_random_search else\
             list(next(all_possible_votes)) # use the iterator; less expensive
        except StopIteration:
            print("This should never happen; you've reached the end of the vote iterator.")
        in_left_result = f_left_type(E, C, V)
        in_right_result = f_right_type(E, C, V)
        # effectively computing f_(left_type)(C, V) - f_(right_type)(C, V)
        # we could compute the symmetic difference to test for strong incomparability
        # right here, but it's not worth it
        diff = list(in_left_result.keys() - in_right_result.keys())
        if len(diff) == 0:
            continue

        return V, diff[0], in_left_result[diff[0]], rounds
    print("Nothing found :(")
    return None
    

def start_finding(seed, election_system, num_candidates, left_type, right_type, num_votes):
    if seed is None:
        seed = time.time_ns()
    random.seed(seed)

    start = time.process_time()
    res = search_example(election_system, num_candidates, num_votes, left_type, right_type)
    elapsed = time.process_time() - start

    if res is None:
        return None

    V, w, witnesses, rounds = res
    # print(w, witnesses)
    # print("|V| = ", len(V))
    # pretty_print(V)
        
    return {
        "seed": seed,
        "rounds": rounds,
        "C": num_candidates,
        "S": 0,
        "V": V,
        "U": [],
        "k": 0, "version": "1.0",
        "date": datetime.datetime.utcnow().ctime(),
        "elapsedTime": elapsed}


# Use this to generate without using the Google Sheets component
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Find examples of plurality control instances that are in some set but not in another")
    parser.add_argument("-election_system", help="Election system")
    parser.add_argument("-num_candidates", type=int, help="Number of candidates")
    parser.add_argument("-num_votes", "-N", type=int, help="Number of random votes (picked with replacement)")
    parser.add_argument("--seed", "-s", type=int, help="Random seed")
    parser.add_argument("--inset", "-i", help="Find an example in this control type")
    parser.add_argument("--notinset", "-n", help="Find an example not in this control type")
    args = parser.parse_args()
    results = start_finding(args.seed, args.election_system, args.num_candidates, args.inset, args.notinset, args.num_votes)
    if results is None:
        print("Nothing found")
        sys.exit(1)
    print(json.dumps(results))