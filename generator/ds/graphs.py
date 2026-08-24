from collections import deque

class WeightedMajorityGraph:
    def __init__(self, candidates, votes):
        self.candidates = sorted(list(candidates))
        self.votes = votes
        num_candidates = len(self.candidates)
        self.adj_matrix = [[None for i in range(num_candidates)] for j in range(num_candidates)] # Using None to represent non edges
        self.edges = EdgeHeap(len(self.candidates)**2)
        for i in range(len(self.candidates)):
            for j in range(len(self.candidates)):
                if self.candidates[i] == self.candidates[j]: 
                    continue
                prefer_i = 0
                prefer_j = 0
                for vote in votes:
                    preference = self.preference(self.candidates[i], self.candidates[j], vote)
                    if preference == 1:
                        prefer_i += 1
                    elif preference == 0:
                        prefer_j += 1
                self.adj_matrix[i][j] = prefer_i - prefer_j
                self.edges.insert(self.candidates[i]+self.candidates[j], prefer_i - prefer_j)
    
    # return 1 if c1 comes before c2 in a list, 0 if c2 comes before c1, raises exception if neither candidate is in the vote
    def preference(self, c1:str, c2:str, l:list) -> int: 
        for i in l: 
            if i == c1:
                return 1
            elif i == c2:
                return 0
        raise ValueError("Neither candidate " + c1 + " or " + c2 + " is in the vote " + str(l))
    
    def __str__(self): 
        return "The WMG is " + str(self.adj_matrix) + ". The edge heap is " + str(self.edges)
    
class EdgeHeap:
    def __init__(self, max_size):
        self.max_size = max_size
        self.weights = dict()
        self.heap = [None] * max_size
        self.size = 0
        
    def insert(self, edge : str, weight : int):
        if self.size < self.max_size: 
            self.size += 1
            self.weights.update({edge : weight})
            self.heap[self.size] = edge
            self.bubble_up(self.size)
            
        else: 
            print("Heap is at max size")
    
    def pop(self) -> str :
        if self.size > 0: 
            rval = self.heap[1]
            self.heap[1] = self.heap[self.size]
            self.size -= 1
            self.bubble_down(1)
            return rval
        else: 
            return None
    
    def bubble_up(self, k : int):
        while k > 1:
            if self.compare_to(self.heap[k], self.heap[k//2]) > 0:
                self.heap[k], self.heap[k//2] = self.heap[k//2], self.heap[k]
                k = k//2
            else: 
                break
    
    def bubble_down(self, k : int): 
        while 2*k <= self.size:
            i = 2*k
            if i < self.size and self.compare_to(self.heap[i], self.heap[i+1]) < 0:
                i += 1
            if self.compare_to(self.heap[k], self.heap[i]) > 0: 
                break
            self.heap[k], self.heap[i] = self.heap[i], self.heap[k]
            k = i   
    
    def compare_to(self, e1 : str, e2 : str) -> int:
        '''
            Returns < 0 if e1 is less than e2
            Returns > 0 if e1 is greater than e2
            Returns 0 if there was an error
        '''
        if self.weights.get(e1) > self.weights.get(e2): #The weight of e1 is higher than e2
            return 1
        elif self.weights.get(e1) < self.weights.get(e2): #The weight of e1 is lowers than e2
            return -1
        else: #e1 and e2 have equal weights
            #Sort lists in decreasing lex order
            p1 = sorted(list(e1))
            p1.reverse() 
            p2 = sorted(list(e2))
            p2.reverse()
            if p1 == p2: #e1 and e2 have the same canidates and same weight (zero weight edges)
                if e1[0] > e2[0]: #e1 source is lex greater than e2
                    return 1
                elif e1[0] < e2[0]: #e2 source is lex greater than e1
                    return -1
                else: # e1 and e2 are the same edge (so they can't be ordered)
                    print("Error:", e1, "and", e2, "are the same edge")
                    return 0
            elif p1[0] > p2[0]: #lex larger candidate from p1 is greater
                return 1
            elif p1[0] < p2[0]: #lex larger candidate form p2 is greater
                return -1
            elif p1[1] > p2[1]: #lex smaller candidate from p1 is greater
                return 1
            elif p1[1] < p2[1]: #lex smaller candidate from p2 is greater
                return -1
            else: 
                print("The same pair of agents was given twice")
                return 0  
                
    def __str__(self):
        return str(self.heap)
    
class DAG:
    def __init__(self, candidates):
        self.V = []
        self.candidates = candidates
        self.adj_list = {c : [] for c in self.candidates}
        self.parents = {c : [] for c in self.candidates}
        
    def add_edge(self, v1, v2):
        self.adj_list[v1].append(v2)
        if not self.is_dag(v1):
            self.adj_list[v1].remove(v2)
        else:
            self.parents[v2].append(v1)
        
    def is_dag(self, s) -> bool:
        visited = {c : False for c in self.candidates}
        stack = deque()
        stack.append(s)
        while len(stack) != 0:
            v = stack.pop()
            if visited.get(v) and v == s:
                return False
            elif not visited.get(v):
                visited.update({v : True})
                for w in self.adj_list.get(v):
                    stack.append(w)
        return True
    
    def get_RP_winner(self):
        # The winner of RP will be the candidate with no incoming edges
        winners = []
        for c in self.parents:
            if self.parents.get(c) == []:
                winners.append(c)
        
        if len(winners) > 1:
            print("Error: There were multiple winners:", winners)
            
        return winners