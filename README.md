# Overview

This repository will allow the user to reproduce the generation of all separations
in the ``Axiomatic Tools for Separating Electoral Control Types, with Applications to Concrete Systems'' paper. The technical report of that paper can be found here: <https://arxiv.org/abs/2606.12039>. The acronym RTR stands for "Resolving Type Relationships," which is what that paper is concerned with.


This repository also has verification code that was used to verify
the separation examples.

All times below are in Eastern time.

**Code Version: 2026-03-17 13:58**

**README Version: 2026-08-21 15:26**

# Computer-Generated Examples

## Requirements
- Python 3 <https://www.python.org/>


### Connecting to the Spreadsheet

Our code pulls data directly from a spreadsheet to see which separations have yet to be found,
and from that, iterates over unresolved cases and tries to find a separation witness for each.

Our spreadsheet can be accessed via the the following [URL](https://docs.google.com/spreadsheets/d/1qdPZjXl3egZ1nRDUYYjC0RSdR-Q_qzxq7IRGoCDCOgM/edit?usp=sharing).

The spreadsheet contains all the information relating to reproducibility, i.e., time of run, duration of run, seed used, etc.

To add your own spreadsheet, you will need to modify `generator/spreadsheet_interactor.py`. More specifically, 
if your spreadsheet follows the same template as ours, then it suffices to only modify the `SPREADSHEET_ID` variable.
Note that the script expects the spreadsheet to have a sheet whose name is that of the election system of concern, that the
election system's winner evaluation rule be implemented in `generator/election_systems.py`, and that the function's name be the same
as that of the sheet.

We note that the `generator/spreadsheet_interactor.py` has default min/max values for the number of candidates and votes, and will
iterate over those ranges, trying all possible values.

### Generating Without the Spreadsheet

Suppose you want to separate two control types `<T1>` and `<T2>`, both about election system `<E>`, without using the spreadsheet. 
Then you can use the script as follows. Pick a number of candidates `<m>` and a number of votes `<n>`,and the script will make sure that the possible separation witnesses it
checks have exactly `<m>` candidates and exactly `<n>` votes. You can then simply run the script by doing:

`python3 separation_witness_generator.py -election_system <E> -num_candidates <m> -num_votes <n> [-seed <int>] -i <T1> -n <T1>`.

Providing a seed is optional and is primarily used to test reproducibility.

By default, the script will only try 1000 samples, but if you wish to increase that number, edit the `NUM_ROUNDS` variable in
`generator/separation_witness_generator.py`. 

Prior to sampling, the script checks if `NUM_ROUNDS` is greater than the number of 
possible votes over the number of candidates selected. If it is, then the script simply iterates over all possible votes in a deterministic way.

You can also individually test an election system's winner rule if you wish. Simply add your input election as a file `<f>` in the `test_elections` directory
(see `test_elections/plurality_test_one.txt` for an example) and run

`python3 election_systems.py -election_system <E> -filepath <f>`.


# Verification of Computer-Generated Examples

## Requirements
- Julia <https://julialang.org/>
  - IterTools package
  - JSON package

## Description

The following checker can be used to verify the computer-generated examples.

Suppose we want to verify that a computer-generated election (C,V), stored in a file called
`election.json`, witnesses that two types T1 and T2 separated under election system E.
(Since our computer-generated examples are about only plurality and veto, E is either plurality or
veto.) Then we can use the script `Control.jl` as follows:

    $ julia Control.jl E election.json T1 T2

The output will show each candidate p such that (C, V, p) is in E-T1 or in E-T2. So if there is a candidate p such 
that (C, V, p) is in E-T1 and not in E-T2, then (C, V) witnesses that E-T1 \not\subseteq E-T2, and if there is a 
candidate p such that (C, V, p) is in E-T2 and not in E-T1, then (C, V) witnesses that E-T2 \not\subseteq E-T1.
Of course, in some cases, both will hold for a given (C, V).


## Runtimes

There is no runtime information available for this checker, as we have a 
separate checker that checks the correctness of *all* our examples (see next 
section).

## Verifying Spreadsheet Information

Using `Verifier.jl`, one can automate the verification process for data in the spreadsheet. The verifier adds a column to each sheet and adds information pertaining to the verification process on each row, indicating success to verify or failure to verify (and the "direction" of the failure).
