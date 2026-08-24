include("./Control.jl")

import JSON
import .Control
using GoogleSheets
using Dates

# Environment variable to indicate path of credentials.json
ENV["GOOGLE_SHEETS_CREDENTIALS"] = normpath(@__DIR__, "..", "credentials.json")

# Program arguments
ELECTION_SYSTEM = ARGS[1]
START_ROW = 2
END_ROW = 277

# Spreadsheet info
SPREADSHEET_ID = "" # add your spreadsheet's ID here
RANGE_NAME = "$(ELECTION_SYSTEM)!A$(START_ROW):U$(END_ROW)"

# Google Sheets API client
client = sheets_client(AUTH_SCOPE_READWRITE)

# Spreadsheet
sheet = Spreadsheet(SPREADSHEET_ID)
range = CellRange(sheet, RANGE_NAME)
data = get(client, range)

# Spreadsheet Columns
@enum SpreadsheetOpts begin
  TYPE1 = 1
  TYPE2 = 2
  OVERALL_STATUS = 3
  LEFT_STATUS = 4
  LDATE = 5
  LTIME = 6
  LSEED = 7
  LNUM_ITERATIONS = 8
  LC = 9
  LV = 10
  LWITNESS = 11
  LJSON = 12
  RIGHT_STATUS = 13
  RDATE = 14
  RTIME = 15
  RSEED = 16
  RNUM_ITERATIONS = 17
  RC = 18
  RV = 19
  RWITNESS = 20
  RJSON = 21
  VSTATUS = 22
  VINFO = 23
end

# Verification Columns
VRESULT_RANGE = "$(ELECTION_SYSTEM)!V$(START_ROW):W$(END_ROW)"
resultrange = CellRange(sheet, VRESULT_RANGE)

# Verification Statuses
VSTATUS_CORRECT, VSTATUS_LMISMATCH, VSTATUS_RMISMATCH, VSTATUS_MISMATCH = "Correct", "Left Mismatch", "Right Mismatch", "Both Mismatch"

# Mismatch counts
mismatch_ct = 0

#=
Verify
 - verify separation witnesses of a given spreadsheet and writes the result and info to the spreadsheet
=#
function verify()
  # status/info to write to spreadsheet
  vresult = fill("", (END_ROW-START_ROW+1, 2))

  # election system
  E = nothing
  if ARGS[1] == "two_nrv"
    E = Control.nrv2
  elseif ARGS[1] == "three_nrv"
    E = Control.nrv3
  elseif ARGS[1] == "four_nrv"
    E = Control.nrv4
  elseif ARGS[1] == "five_nrv"
    E = Control.nrv5
  elseif ARGS[1] == "bucklin"
    E = Control.bucklin
  elseif ARGS[1] == "fallback"
    E = Control.fallback
  elseif ARGS[1] == "llull"
    E = Control.llull
  elseif ARGS[1] == "copeland"
    E = Control.copeland
  elseif ARGS[1] == "schulze"
    E = Control.schulze
  elseif ARGS[1] == "ranked_pairs"
    E = Control.rankedpairs
  end

  # loop through each row of data
  for (i, row) in enumerate(eachrow(data.values))
    starttime = now() # to keep track of run duration
    
    lvresult = true # result of left separation witness
    rvresult = true # result of right separation witness

    # check left separation witness for not-subset cases
    if !ismissing(row[Int(LEFT_STATUS)]) && row[Int(LEFT_STATUS)] == "NOT-SUBSET"
      # read data for left witness
      json = JSON.parse(row[Int(LJSON)])
      C = [Char('`' + i) for i=1:json["C"]]
      V = Vector{Vector{Char}}()
      S = Vector{Char}([Char('`' + length(C) + i) for i=1:json["S"]])
      U = Vector{Vector{Char}}()
      k = json["k"]

      for v in json["V"]
        if typeof(v[1]) == String
          push!(V, [i[1] for i in v])
        else
          push!(V, [Char('a' + i) for i in v])
        end
      end

      for v in json["U"]
        if typeof(v[1]) == String
          push!(U, [i[1] for i in v])
        else
          push!(U, [Char('a' + i) for i in v])
        end
      end

      # results
      m1res = Control.test_control(row[Int(TYPE1)], E, C, S, V, U, k)
      m2res = Control.test_control(row[Int(TYPE2)], E, C, S, V, U, k)

      lvresult = !⊆(keys(m1res), keys(m2res))
    end

    # check right separation witness for not-subset cases
    if !ismissing(row[Int(RIGHT_STATUS)]) && row[Int(RIGHT_STATUS)] == "NOT-SUBSET"
      # read data for right witness
      json = JSON.parse(row[Int(RJSON)])
      C = [Char('`' + i) for i=1:json["C"]]
      V = Vector{Vector{Char}}()
      S = Vector{Char}([Char('`' + length(C) + i) for i=1:json["S"]])
      U = Vector{Vector{Char}}()
      k = json["k"]

      for v in json["V"]
        if typeof(v[1]) == String
          push!(V, [i[1] for i in v])
        else
          push!(V, [Char('a' + i) for i in v])
        end
      end

      for v in json["U"]
        if typeof(v[1]) == String
          push!(U, [i[1] for i in v])
        else
          push!(U, [Char('a' + i) for i in v])
        end
      end

      # results
      m1res = Control.test_control(row[Int(TYPE1)], E, C, S, V, U, k)
      m2res = Control.test_control(row[Int(TYPE2)], E, C, S, V, U, k)

      rvresult = !⊆(keys(m2res), keys(m1res))
    end

    # set verification status
    if lvresult && rvresult
      vresult[i, 1] = VSTATUS_CORRECT
    elseif lvresult
      vresult[i, 1] = VSTATUS_RMISMATCH
    elseif rvresult
      vresult[i, 1] = VSTATUS_LMISMATCH
    else
      vresult[i, 1] = VSTATUS_MISMATCH
    end

    endtime = now() # to keep track of run duration
    duration = Dates.value(endtime-starttime) # run duration
    
    # set verification information
    vresult[i, 2] = JSON.json(Dict{String, Any}("date" => "$(Dates.format(starttime, Dates.RFC1123Format))","elapsedTime" => duration/1000))

    # print results
    printvresults(i, row, lvresult, rvresult)
  end

  # write to data spreadsheet
  update!(client, resultrange, vresult)
end

#=
Print_v_results
 - Print verification result of each data row
 - Print template:
  "1.(result) Type 1 ? Type 2 = Overall status
     (result) Left status
     (result) Right status"
=#
function printvresults(index, row, lverified, rverified)
  global mismatch_ct

  println("$(index).($(lverified && rverified)) $(row[Int(TYPE1)]) ? $(row[Int(TYPE2)]) = $(row[Int(OVERALL_STATUS)])")
  println((" " ^ floor(Int, log10(index))) * "L:($(lverified)) $(row[Int(LEFT_STATUS)])")
  if (!lverified)
    println((" " ^ (floor(Int, log10(index)) + 2)) * "-> witness: $(row[Int(LWITNESS)])")
    mismatch_ct += 1
  end
  println((" " ^ floor(Int, log10(index))) * "R:($(rverified)) $(row[Int(RIGHT_STATUS)])")
  if (!rverified)
    println((" " ^ (floor(Int, log10(index)) + 2)) * "-> witness: $(row[Int(RWITNESS)])")
    mismatch_ct += 1
  end
  println("")
end

# main function
function main()
  verify()
  println("Total mismatch: $(mismatch_ct)")
end

if abspath(PROGRAM_FILE) == @__FILE__
  main()
end
