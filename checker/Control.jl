module Control

import IterTools
import JSON

@enum ControlType CC DC

@enum WinnerModel UW NUW

@enum TieHandling TP TE

function plurality(C, V::Vector{Vector{Char}}, w::WinnerModel)
    if length(C) == 0
        return Vector{Char}()
    end

    scores = Dict{Char,Int}()

    for c in C
        scores[c] = 0
    end

    for v in V
        scores[v[1]] += 1
    end

    maxscore = maximum(values(scores))
    winners = [c for (c, s) in scores if s == maxscore]

    if (w == UW) && (length(winners) > 1)
        winners = Vector{Char}()
    end

    return winners
end


function veto(C, V::Vector{Vector{Char}}, w::WinnerModel)
    if length(C) == 0
        return Vector{Char}()
    end

    scores = Dict{Char,Int}()

    for c in C
        scores[c] = length(V)
    end

    for v in V
        scores[v[length(v)]] -= 1
    end

    maxscore = maximum(values(scores))
    winners = [c for (c, s) in scores if s == maxscore]

    if (w == UW) && (length(winners) > 1)
        winners = Vector{Char}()
    end

    return winners
end

function approval(C, V::Vector{Vector{Char}}, w::WinnerModel)
    if length(C) == 0
        return Vector{Char}()
    end

    scores = Dict{Char,Int}()

    for c in C
        scores[c] = 0
    end

    for v in V
        for c in v
            scores[c] += 1
        end
    end

    maxscore = maximum(values(scores))
    winners = [c for (c, s) in scores if s == maxscore]

    if (w == UW) && (length(winners) > 1)
        winners = Vector{Char}()
    end

    return winners
end

#= 
NRV
 - Voter gives a candidate a score in the range 1:k, which is then
 normalized.
 - Candidates with the highest score are the winners.

 * NOTE: The set of voters, V, is not masked. We work around this by ignoring
 the scores of candidates not in the set of candidates, C.
 * NOTE: Currently have implementations for 2/3/4/5-NRV
=#
function nrv(C, V::Vector{Vector{Char}}, k, w::WinnerModel)
    if length(C) == 0
        return Vector{Char}()
    end

    # since we have to normalize the score, the data type should be a rational
    scores = Dict{Char,Rational{Int}}()

    for c in C
        scores[c] = 0
    end

    for (i, v) in enumerate(V)
        # finding the max score, m, and min score, n, of all the candidates in C for normalization
        m = typemin(Int)
        n = typemax(Int)
        for c in C
            if v[c - '`']-'a' > m
                m = v[c - '`']-'a'
            end
            if v[c - '`']-'a' < n
                n = v[c - '`']-'a'
            end
        end

        (m <= k && m >= 0) || error("Invalid score for voter $(i)") # error checking
        for c in C
            scores[c] += (m == n ? 0 : (k * (v[c - '`']-'a' - n)) // (m - n)) # normalization
        end
    end

    maxscore = maximum(values(scores))
    winners = [c for (c, s) in scores if s == maxscore]

    if (w == UW) && (length(winners) > 1)
        winners = Vector{Char}()
    end

    return winners
end

function nrv2(C, V::Vector{Vector{Char}}, w::WinnerModel) # 2-NRV
    return nrv(C, V, 2, w)
end

function nrv3(C, V::Vector{Vector{Char}}, w::WinnerModel) # 3-NRV
    return nrv(C, V, 3, w)
end

function nrv4(C, V::Vector{Vector{Char}}, w::WinnerModel) # 4-NRV
    return nrv(C, V, 4, w)
end

function nrv5(C, V::Vector{Vector{Char}}, w::WinnerModel) # 5-NRV
    return nrv(C, V, 5, w)
end

function copeland(C, V::Vector{Vector{Char}}, w::WinnerModel)
    if length(C) == 0
        return Vector{Char}()
    end

    scores = Dict{Char, Float64}()

    for c in C
        scores[c] = 0
    end

    for cands in IterTools.subsets(C, 2)
        votes = 0
        for v in V
            if findfirst(item -> item == cands[1], v) < findfirst(item -> item == cands[2], v)
                votes += 1
            end
        end

        oppvotes = length(V) - votes

        if votes > oppvotes
            scores[cands[1]] += 2
        elseif votes == oppvotes
            scores[cands[1]] += 1
            scores[cands[2]] += 1
        else
            scores[cands[2]] += 2
        end
    end

    maxscore = maximum(values(scores))
    winners = [c for (c, s) in scores if s == maxscore]

    if (w == UW) && (length(winners) > 1)
        winners = Vector{Char}()
    end

    return winners
end
function llull(C, V::Vector{Vector{Char}}, w::WinnerModel)
    if length(C) == 0
        return Vector{Char}()
    end

    scores = Dict{Char, Float64}()

    for c in C
        scores[c] = 0
    end

    for cands in IterTools.subsets(C, 2)
        votes = 0
        for v in V
            if findfirst(item -> item == cands[1], v) < findfirst(item -> item == cands[2], v)
                votes += 1
            end
        end

        oppvotes = length(V) - votes

        # Llull / Copeland^1: win = 1, tie = 1, lose = 0
        if votes > oppvotes
            scores[cands[1]] += 1
        elseif votes == oppvotes
            scores[cands[1]] += 1
            scores[cands[2]] += 1
        else
            scores[cands[2]] += 1
        end
    end

    maxscore = maximum(values(scores))
    winners = [c for (c, s) in scores if s == maxscore]

    if (w == UW) && (length(winners) > 1)
        winners = Vector{Char}()
    end

    return winners
end

function schulze(C, V::Vector{Vector{Char}}, w::WinnerModel)
    if length(C) == 0
        return Vector{Char}()
    end

    C = sort(C)
    
    #edge matrix with weighted edges
    dist = Dict{Tuple{Char, Char}, Int64}()
    
    for c1 in C
        for c2 in C
            dist[(c1, c2)] = 0
        end
    end

    #construct the weighted majority graph
    #for each set of candidates
    for cands in IterTools.subsets(C, 2)
        votes = 0
        for v in V
            #if voter v prefers first candidate
            if findfirst(item -> item == cands[1], v) < findfirst(item -> item == cands[2], v)
                votes += 1
            end
        end
        dist[(cands[1], cands[2])] = votes - (length(V) - votes)
        dist[(cands[2], cands[1])] = -1*dist[(cands[1], cands[2])]
    end
    
    #floyd-warshall algorithm
    for k in C
        for i in C
            for j in C
                if dist[(i, j)] < minimum([dist[(i, k)], dist[(k, j)]])
                    dist[(i, j)] = minimum([dist[(i, k)], dist[(k, j)]])
                end
            end
        end
    end

    winners = Vector{Char}()

    #if the path from i to j is longer (or equal in length) than
    #the path from j to i for all j, then i is a winner
    for i in C
        beats = true
        for j in C
            if dist[(i, j)] < dist[(j, i)]
                beats = false
            end
        end
        if beats
            push!(winners, i)
        end
    end

    if (w == UW) && (length(winners) > 1)
        winners = Vector{Char}()
    end

    return winners
end

function rankedpairs(C, V::Vector{Vector{Char}}, w::WinnerModel)
    if length(C) == 0
        return Vector{Char}()
    end

    #priority queue of edges in weighted majority graph
    pq = Vector{Tuple{Char, Char, Int64}}()

    #for each pairing of candidates add appropriate edge to priority queue
    for cands in IterTools.subsets(C, 2)
        votes = 0
        for v in V
            #if candidate 1 beats candidate 2
            if findfirst(item -> item == cands[1], v) < findfirst(item -> item == cands[2], v)
                votes += 1
            end
        end
        edgeweight = votes - (length(V) - votes)
        push!(pq, (cands[1], cands[2], edgeweight))
        push!(pq, (cands[2], cands[1], -1*edgeweight))
    end

    #sort by tie breaking method to get queue in priority order
    sort!(pq, lt=lessthan)

    #directed acyclic graph where each candidate (a Char) maps to a Tuple
    #the first vector in the tuple is a list of the candidates that beat the candidate
    #the second vector is the list of the candidates that the candidate beats
    graph = Dict{Char, Tuple{Vector{Char}, Vector{Char}}}()
    for c in C
        graph[c] = (Vector{Char}(), Vector{Char}())
    end

    #add edges to dag until one candidate's second vector has all other candidates
    while !done(graph, C)&&length(pq)>0
        #pop edge off the priority queue
        newedge = popfirst!(pq)
        #put edge in graph if not already in from transitivity and does not create cycle
        updateGraph(graph, newedge[1], newedge[2])
    end

    winners = Vector{Char}()
    for c in C
        if length(graph[c][2]) == length(C)-1
            push!(winners, c)
        end
    end

    return winners
end

#adds (w, l) edge to dag if it should and updates transitivity for graph
function updateGraph(graph, w::Char, l::Char)
    #if l does not already beat or get beaten by w
    if !((l in graph[w][1])||(l in graph[w][2]))
        push!(graph[w][2], l) #add l to w's loser list
        push!(graph[l][1], w) #add w to l's winner list
        #transitivity
        for i in graph[w][1] #for each candidate that beats w
            updateGraph(graph, i, l) #add l to that candidate's loser list
        end
        for j in graph[l][2] #for each candidate that loses to l
            updateGraph(graph, w, j) #add w to that candidate's winner list
        end
    end
end

#checks if a candidate has become the source for the dag
function done(graph, C)
    for c in C
        if length(graph[c][2]) == length(C)-1
            return true
        end
    end
    return false
end

#sorting/tie-breaking function for priority queue
function lessthan(x::Tuple{Char, Char, Int64}, y::Tuple{Char, Char, Int64})
    if x[3] > y[3] #x has larger edge weight
        return true
    elseif x[3] < y[3] #y has larger edge weight
        return false        
    else #equal edge weights
        if max(x[1], x[2]) > max(y[1], y[2]) #lex larger x beats lex larger y
            return true
        elseif max(x[1], x[2]) < max(y[1], y[2]) #lex larger y beats lex larger x
            return false
        else #tie in lex largest candidate
            if min(x[1], x[2]) > min(y[1], y[2]) #lex smaller x beats lex smaller y
                return true
            elseif min(x[1], x[2]) < min(y[1], y[2]) #lex smaller y beats lex larger x
                return false
            else #comparing 0 weight edges of same two candidates
                return x[1]>y[1]
            end
        end
    end
end

#=
Bucklin Voting
 - Voter gives a (strict) linear order over the set of candidate, C.
 - Candidate with the smallest Bucklin score, k, and the largest level k score are the winners.

 * NOTE: Bucklin voting is a special case of fallback voting, with each voter approving all candidates.
=#
function bucklin(C, V::Vector{Vector{Char}}, w::WinnerModel)
    for (i, v) in enumerate(V)
        length(v) == length(C) || error("Invalid vote for voter " + i) # error checking
    end

    return fallback(C, V, w)
end

#=
Fallback Voting
 - Voter gives a (strict) linear order over the set of candidate, C, but can "disapprove" of some
 candidates.
 - Candidate with the smallest fallback score, k, and the largest level k score are the winners.
 If no such candidate exists, candidates with the largest approval score are the winners
=#
function fallback(C, V::Vector{Vector{Char}}, w::WinnerModel)
    if length(C) == 0
        return Vector{Char}()
    end

    # PV can produce an empty subelection (|V| = 0).
    if isempty(V)
        if w == UW
            return (length(C) == 1) ? Char[first(C)] : Char[]
        else
            return copy(C)
        end
    end

    scores = Dict{Char,Int}()
    for c in C
        scores[c] = 0
    end

    maj = floor(length(V) / 2) + 1  # strict majority threshold, integer

    maxlength = maximum(length.(V))
    for i in 1:maxlength
        for v in V
            if i <= length(v)
                scores[v[i]] += 1
            end
        end

        maxscore = maximum(values(scores))

        # check for Bucklin/fallback score 
        # if last iteration, compute approval score
        if maxscore >= maj || i == maxlength
            winners = Char[c for (c, s) in scores if s == maxscore]

            if (w == UW) && (length(winners) > 1)
                return Char[]
            end

            return winners
        end
    end
end


function maskVotes(C, V, E)
    if E == nrv2 || E == nrv3 || E == nrv4 || E == nrv5
        return V
    end

    return [[c for c in v if c in C] for v in V]
end

function pv(E, C, V::Vector{Vector{Char}}, ctype::ControlType, t::TieHandling, w::WinnerModel)
    results = Dict{Char,Vector{Vector{Char}}}()

    for i in IterTools.subsets(eachindex(V))
        w1 = E(C, V[i], (t == TE) ? UW : NUW)
        w2 = E(C, V[setdiff(eachindex(V), i)], (t == TE) ? UW : NUW)
        winners = E(∪(w1, w2), maskVotes(∪(w1, w2), V, E), w)

        if ctype == CC
            for c in winners
                results[c] = V[i]
            end
        elseif ctype == DC
            losers = setdiff(C, winners)

            for l in losers
                results[l] = V[i]
            end
        end
    end

    return results
end

function pc(E, C, V::Vector{Vector{Char}}, ctype::ControlType, t::TieHandling, w::WinnerModel)
    results = Dict{Char,Vector{Char}}()

    for i in IterTools.subsets(eachindex(C))
        w1 = E(C[i], maskVotes(C[i], V, E), (t == TE) ? UW : NUW)
        survived = ∪(C[setdiff(eachindex(C), i)], w1)
        winners = E(survived, maskVotes(survived, V, E), w)

        if ctype == CC
            for c in winners
                results[c] = C[i]
            end
        elseif ctype == DC
            losers = setdiff(C, winners)

            for l in losers
                results[l] = C[i]
            end
        end
    end

    return results
end

function rpc(E, C, V::Vector{Vector{Char}}, ctype::ControlType, t::TieHandling, w::WinnerModel)
    results = Dict{Char,Vector{Char}}()

    for i in IterTools.subsets(eachindex(C))
        w1 = E(C[i], maskVotes(C[i], V, E), (t == TE) ? UW : NUW)
        w2 = E(C[setdiff(eachindex(C), i)], maskVotes(C[setdiff(eachindex(C), i)], V, E), (t == TE) ? UW : NUW)
        winners = E(∪(w1, w2), maskVotes(∪(w1, w2), V, E), w)

        if ctype == CC
            for c in winners
                results[c] = C[i]
            end
        elseif ctype == DC
            losers = setdiff(C, winners)

            for l in losers
                results[l] = C[i]
            end
        end
    end

    return results
end

function ac(E, C, S::Vector{Char}, V::Vector{Vector{Char}}, k, ctype::ControlType, w::WinnerModel)
    results = Dict{Char,Vector{Char}}()

    for i = 0:k
        for j in IterTools.subsets(eachindex(S), i)
            winners = E(∪(C, S[j]), maskVotes(∪(C, S[j]), V, E), w)

            if ctype == CC
                for c in ∩(C, winners)
                    results[c] = S[j]
                end
            elseif ctype == DC
                losers = setdiff(C, winners)

                for l in losers
                    results[l] = S[j]
                end
            end
        end
    end

    return results
end

function dc(E, C, V::Vector{Vector{Char}}, k, ctype::ControlType, w::WinnerModel)
    results = Dict{Char,Vector{Char}}()

    for i = length(C):-1:length(C)-k
        for j in IterTools.subsets(eachindex(C), i)
            winners = E(C[j], maskVotes(C[j], V, E), w)

            if ctype == CC
                for c in winners
                    results[c] = C[setdiff(eachindex(C), j)]
                end
            elseif ctype == DC
                losers = setdiff(C, winners)

                for l in losers
                    if !(l in C[setdiff(eachindex(C), j)])
                        results[l] = C[setdiff(eachindex(C), j)]
                    end
                end
            end
        end
    end

    return results
end

function dv(E, C, V::Vector{Vector{Char}}, k, ctype::ControlType, w::WinnerModel)
    results = Dict{Char,Vector{Vector{Char}}}()

    for i = length(V):-1:length(V)-k
        for j in IterTools.subsets(eachindex(V), i)
            # Note this assumes all votes in V are subsets of C,
            # otherwise we would use maskVotes
            winners = E(C, V[j], w)

            if ctype == CC
                for c in winners
                    results[c] = V[setdiff(eachindex(V), j)]
                end
            elseif ctype == DC
                losers = setdiff(C, winners)

                for l in losers
                    results[l] = V[setdiff(eachindex(V), j)]
                end
            end
        end
    end

    return results
end

function av(E, C, V::Vector{Vector{Char}}, U::Vector{Vector{Char}}, k, ctype::ControlType, w::WinnerModel)
    results = Dict{Char,Vector{Vector{Char}}}()

    for i = 0:k
        for j in IterTools.subsets(eachindex(U), i)
            winners = E(C, ∪(V, U[j]), w)

            if ctype == CC
                for c in winners
                    results[c] = U[j]
                end
            elseif ctype == DC
                losers = setdiff(C, winners)

                for l in losers
                    results[l] = U[j]
                end
            end
        end
    end

    return results
end

function uac(E, C, S, V::Vector{Vector{Char}}, ctype::ControlType, w::WinnerModel)
    return ac(E, C, S, V, length(S), ctype, w)
end

function test_control(ctstr, E, C, S, V, U, k)
    ctype = nothing
    f = nothing
    t = nothing
    w = nothing
    ctypeparts = split(ctstr, "-")

    if ctypeparts[1] == "CC"
        ctype = CC
    elseif ctypeparts[1] == "DC"
        ctype = DC
    else
        println(stderr, "Unrecognized control type ", ctypeparts[1], ", skipping")
        return
    end

    if ctypeparts[2] == "PV"
        f = pv
    elseif ctypeparts[2] == "PC"
        f = pc
    elseif ctypeparts[2] == "RPC"
        f = rpc
    elseif ctypeparts[2] == "AC"
        f = ac
    elseif ctypeparts[2] == "DC"
        f = dc
    elseif ctypeparts[2] == "DV"
        f = dv
    elseif ctypeparts[2] == "AV"
        f = av
    elseif ctypeparts[2] == "UAC"
        f = uac
    else
        println(stderr, "Unrecognized control type ", ctypeparts[2], ", skipping")
        return
    end

    if length(ctypeparts) == 4
        if ctypeparts[3] == "TP"
            t = TP
        elseif ctypeparts[3] == "TE"
            t = TE
        else
            println(stderr, "Unrecognized tie-handling protocol ", ctypeparts[3], ", skipping")
            return
        end
    end

    if ctypeparts[length(ctypeparts)] == "UW"
        w = UW
    elseif ctypeparts[length(ctypeparts)] == "NUW"
        w = NUW
    else
        println(stderr, "Unrecognized winner model ", ctypeparts[length(ctypeparts)], ", skipping")
        return
    end

    if !isnothing(t)
        # Type 1
        return f(E, C, V, ctype, t, w)
    elseif ctypeparts[2] == "AC"
        # Type 2
        return f(E, C, S, V, k, ctype, w)
    elseif ctypeparts[2] in ("DC", "DV")
        # Type 3
        return f(E, C, V, k, ctype, w)
    elseif ctypeparts[2] == "AV"
        # Type 4
        return f(E, C, V, U, k, ctype, w)
    elseif ctypeparts[2] == "UAC"
        # Type 5
        return f(E, C, S, V, ctype, w)
    end
end

if abspath(PROGRAM_FILE) == @__FILE__
    tvote = JSON.parsefile(ARGS[1])
    C = [Char('`' + i) for i = 1:tvote["C"]]
    V = Vector{Vector{Char}}()
    S = Vector{Char}([Char('`' + length(C) + i) for i = 1:tvote["S"]])
    U = Vector{Vector{Char}}()
    k = tvote["k"]
    E = nothing

    for v in tvote["V"]
        push!(V, [i[1] for i in v])
    end

    for v in tvote["U"]
        push!(U, [i[1] for i in v])
    end

    if lowercase(ARGS[2]) == "plurality"
        E = Control.plurality
    elseif lowercase(ARGS[2]) == "veto"
        E = Control.veto
    elseif lowercase(ARGS[2]) == "approval"
        E = Control.approval
    elseif lowercase(ARGS[2]) == "two_nrv"
        E = Control.nrv2
    elseif lowercase(ARGS[2]) == "llull"
        E = Control.llull
    elseif lowercase(ARGS[2]) == "copeland"
        E = Control.copeland
    elseif lowercase(ARGS[2]) == "schulze"
        E = Control.schulze
    elseif lowercase(ARGS[2]) == "ranked_pairs"
        E = Control.rankedpairs
    elseif lowercase(ARGS[2]) == "bucklin"
        E = Control.bucklin
    elseif lowercase(ARGS[2]) == "fallback"
        E = Control.fallback
    
    
    else
        println(stderr, "This only checks plurality, veto and approval")
        exit(1)
    end

    for ctstr in ARGS[3:length(ARGS)]
        println(ctstr, " ", keys(Control.test_control(ctstr, E, C, S, V, U, k)))
    end
end

end
