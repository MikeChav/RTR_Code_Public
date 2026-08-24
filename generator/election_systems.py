import argparse
from copy import deepcopy
import re
import math
from fractions import Fraction
from ds.graphs import DAG, WeightedMajorityGraph


''' 
See `plurality` for an example
Each function takes in a set of candidates and a set of votes; you may need to 
adapt that for your needs. `candidates` is a list of characters, and `votes` is 
a set of permutations `candidates` i.e., a list of lists of characters.
Return: list of *winners*
'''
def plurality(votes, candidates):
    if len(candidates) == 0:
        return []
    
    counts = {c: 0 for c in candidates}
    for vote in votes:
        counts[vote[0]] += 1
    potential_winner = max(counts, key=counts.get)
    return [t for t in candidates if counts[t] == counts[potential_winner]]


def one_nrv(votes, candidates):
    return normalized_range_voting(votes, candidates, 1)


def two_nrv(votes, candidates):
    return normalized_range_voting(votes, candidates, 2)


def three_nrv(votes, candidates):
    return normalized_range_voting(votes, candidates, 3)


def four_nrv(votes, candidates):
    return normalized_range_voting(votes, candidates, 4)


def five_nrv(votes, candidates):
    return normalized_range_voting(votes, candidates, 5)


def normalized_range_voting(votes, candidates, k):
    '''
    MCC Note 12/9: 
        None of this should matter, but we are keeping it to have a consistent
        approach (we've already begun generating witnesses)
    '''
    # make a sorted list of candidates to match votes and allow for subscript access
    candidates_list = sorted(list(candidates)) 
    if len(candidates_list) == 0:
        return []

    counts = {c : 0 for c in candidates_list}
    for vote in votes: 
        m = max(vote)
        n = min(vote)
        if m == n:
            # vote is not counted if they don't have a preference among the candidates
            continue 
        normalized_vote = [Fraction(k*(s-n), m-n) for s in vote]
        # for i in range(len(normalized_vote)):
        for i, score in enumerate(normalized_vote):
            counts[candidates_list[i]] += score
    potential_winner = max(counts, key=counts.get)
    # return a list of winners
    return [t for t in candidates_list if counts[t] == counts[potential_winner]] 


def llull(votes, candidates):
    # equivalent to copeland-alpha where alpha = 1
    # if no candidates in election, no winners
    if len(candidates) == 0:
        return []
    #initialize all points to 0
    points = {c: 0 for c in candidates}
    candidates = list(candidates)
    # find all possible head-to-head combinations
    cpairs = [(c1, c2) for idx, c1 in enumerate(candidates) for c2 in candidates[idx + 1:]]
    # print(cpairs)
    for c1, c2 in cpairs:
        # make sure candidates are distinct
        if c1 != c2:
            p1 = 0 # c1 votes in c1/c2 head to head
            p2 = 0 # c2 votes  
            for voter in votes:
                # increment p1 or p2 based on which candidate is first in preference list
                for c in voter:
                    if c == c1:
                        p1 += 1
                        break
                    if c == c2:
                        p2 += 1
                        break
            # for cases p1>p2, p1=p2, p1<p2, accumulate points
            if p1 > p2: # c1 won
                points[c1] += 1
            elif p2 > p1:# c2 won
                points[c2] += 1
            else: # tie
                points[c1] += 1 # alpha = 1
                points[c2] += 1
    maxpoints = max(points.values())
    return [k for k, v in points.items() if v == maxpoints]


def copeland(votes, candidates):
    # copeland-alpha where alpha = 0.5
    # if no candidates in election, no winners
    if len(candidates) == 0:
        return []
    #initialize all points to 0
    candidates = list(candidates)
    points = {c: 0 for c in candidates}
    # find all possible head-to-head combinations
    cpairs = [(c1, c2) for idx, c1 in enumerate(candidates) for c2 in candidates[idx + 1:]]
    for c1, c2 in cpairs:
        # make sure candidates are distinct
        if c1 != c2:
            p1 = 0 # c1 votes in c1/c2 head to head
            p2 = 0 # c2 votes  
            for voter in votes:
                # increment p1 or p2 based on which candidate is first in preference list
                for c in voter:
                    if c == c1:
                        p1 += 1
                        break
                    if c == c2:
                        p2 += 1
                        break
            # for cases p1>p2, p1=p2, p1<p2, accumulate points
            if p1 > p2: # c1 won
                points[c1] += 2
            elif p2 > p1:# c2 won
                points[c2] += 2
            else: # tie
                # alpha = 0.5, but we're doubling points to keep all integers
                points[c1] += 1 
                points[c2] += 1
    maxpoints = max(points.values())
    return [k for k, v in points.items() if v == maxpoints]


'''
Adapted from "A new monotonic, clone-independent, reversal symmetric, and 
condorcet-consistent single winner election system" by M. Schulze (2010)
'''
def schulze(votes, candidates):
    candidates_list = sorted(list(candidates))
    wmg = WeightedMajorityGraph(candidates, votes)
    num_candidates = len(candidates_list)
    P = [[None for i in range(num_candidates)] for j in range(num_candidates)]
    for i in range(len(candidates_list)):
        for j in range(len(candidates_list)):
            if i != j: 
                P[i][j] = wmg.adj_matrix[i][j]

    for i in range(len(candidates_list)):
        for j in range(len(candidates_list)):
            if i != j:
                for k in range(len(candidates_list)):
                    if i != k:
                        if j != k:
                            if P[j][k] < min(P[j][i], P[i][k]):
                                P[j][k] = min(P[j][i], P[i][k])

    winners = [True] * len(candidates_list)
    for i in range(len(candidates_list)):
        for j in range(len(candidates_list)):
            if i != j:
                if P[j][i] > P[i][j]:
                    winners[i] = False

    return [candidates_list[i] for i, bool in enumerate(winners) if bool == True]
                

def ranked_pairs(votes, candidates):
    wmg = WeightedMajorityGraph(candidates, votes)
    dag = DAG(candidates)
    while wmg.edges.size > 0:
        edge = wmg.edges.pop()
        dag.add_edge(edge[0], edge[1])
    return dag.get_RP_winner()


def fallback(votes, candidates):
    # no candidates -> no winners
    if len(candidates) == 0:
        return []
    # no votes -> all candidates have same scores, all winners
    if len(votes) == 0:
        return candidates
    # strict maj threshold does not change depending on vote length
    maj_threshold = math.floor(len(votes) / 2) + 1
    # accumulated scores for each candidate
    i_scores = {c: 0 for c in candidates}
    # find max length of all votes, because votes may not include all candidates
    max_l = 0
    for v in votes:
        if len(v) > max_l:
            max_l = len(v)
    # accumulate scores for each position i and test if they reach the majority threshold
    for i in range(0, max_l):
        # update each candidate's score 
        for v in votes:
            # if i is a valid position in vote v
            if i < len(v):
                i_scores[v[i]] += 1 # increment score of candidate at position i
        
        # max among i-scores is needed to test for Bucklin score
        max_k_score = max(i_scores.values())
        # if Bucklin score found OR last iteration (just do plurality winner)
        if max_k_score >= maj_threshold or i >= max_l-1:
            return [c for c in i_scores if i_scores[c] == max_k_score]


def bucklin(votes, candidates):
    for v in votes:
        if len(v) != len(candidates):
            # error: vote vector must include all candidates
            raise Exception("invalid vote")
    return fallback(votes, candidates)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Use this to test your implemented election system.")
    parser.add_argument("-election_system", help="Election system")
    parser.add_argument("-filepath", "-fp", help="The path to the file containing the votes/candidates")
    args = parser.parse_args()
    
    if args.election_system == "normalized_range_voting":
        print( "NRV")
        try: 
            with open(args.filepath, "r") as f: 
                num_candidates = int(f.readline())
                k = int(f.readline())
                votes = [re.split("\s*,\s*", line.strip()) for line in f.readlines()]
                print(locals()[args.election_system]([[int(s) for s in vote] for vote in votes], [chr(ord('a') + x) for x in range(num_candidates)], k))
        except Exception as e: 
            print(e)
            
    else: 
        try:
            with open(args.filepath, "r") as f:
                num_candidates = int(f.readline())
                votes = [re.split("\s*>\s*", line.strip()) for line in f.readlines()]
                print(locals()[args.election_system](votes, [chr(ord('a') + x) for x in range(num_candidates)]))
        except Exception as e:
            print(e)