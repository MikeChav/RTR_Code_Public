# This file is adapted from the quickstart.py file provided in the 
# Google Sheets Documentation found at https://developers.google.com/sheets/api/quickstart/python

import os.path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from separation_witness_generator import start_finding
from election_systems import *
import json
import time
import itertools
import argparse

############## USER OPTIONS ###################
# can be controlled via direct editing, or via CLI
# when trying to fill out a spreadsheet, I personally find
# it easier to just play with the settings here while running
# the script in my IDE

ELECTION_SYSTEM = "ranked_pairs"
START_ROW = 211
END_ROW = 277
MIN_NUM_CANDIDATES = 3
MAX_NUM_CANDIDATES = 4
MIN_NUM_VOTES = 3
MAX_NUM_VOTES = 6

###############################################

# If modifying these scopes, delete the file token.json.
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']


# ID of Spreadsheet; not sure if it leaks identity
SPREADSHEET_ID = '' # add your spreadsheet's ID here
RANGE_NAME = '%s!A%s:U%s' % (ELECTION_SYSTEM, START_ROW, END_ROW)

# just the num of vars that follow
NUM_OPTIONS = 21

# For convenience
TYPE1, TYPE2, OVERALL_STATUS, LEFT_STATUS, LDATE, LTIME, LSEED, LNUM_ITERATIONS, LC, LV, LWITNESS, LJSON, \
    RIGHT_STATUS, RDATE, RTIME, RSEED, RNUM_ITERATIONS, RC, RV, RWITNESS, RJSON = range(NUM_OPTIONS)


# From Google; implements the login + saving of credentials after logging in
# Returns a credentials object
def get_credentials():
    creds = None
    # The file token.json stores the user's access and refresh tokens, and is
    # created automatically when the authorization flow completes for the first time.
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    # If there are no (valid) credentials available, let the user log in.
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        # Save the credentials for the next run
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    return creds


# main function that filters through the spreadsheet rows and calls the relevant functions to 
# populate them
def main():

    # if the last x cells of a  row are empty, Google Sheets returns of an array without space for those cells
    def expand_row(row):
        return row + ['']*(NUM_OPTIONS-len(row))

    # Take in a row (array) and data, and updates the values of the row array and returns that object
    # could use `nonlocal` but it's better to avoid side effects
    def update_row_data(row, data, prefix):

        def get_var(pre, suff):
            return globals()[pre+suff]

        row[get_var(prefix, "_STATUS")] = "NOT-SUBSET"
        row[get_var(prefix[0], "DATE")] = data["date"]
        row[get_var(prefix[0], "TIME")] = str(data["elapsedTime"])
        row[get_var(prefix[0], "SEED")] = data["seed"]
        row[get_var(prefix[0], "C")] = data["C"]
        row[get_var(prefix[0], "V")] = len(data["V"])
        row[get_var(prefix[0], "NUM_ITERATIONS")] = data["rounds"]
        row[get_var(prefix[0], "WITNESS")] = "(%s, %s)" % (data["C"], data["V"])
        row[get_var(prefix[0], "JSON")] = json.dumps(data)

        return row

    # For two given types, calls the relevant function to find the right separation witness, and updates the row array
    def find_and_update(type1, type2, direction):
        nonlocal row, seed
        print("Search for %s vs %s" % (type1, type2))
        for num_candidates, num_votes in itertools.product(range(MIN_NUM_CANDIDATES, MAX_NUM_CANDIDATES+1),\
             range(MIN_NUM_VOTES, MAX_NUM_VOTES + 1)):
            if num_candidates == 1 and num_votes > 1:
                continue # more votes do not matter in our case
            print("Trying with |C|=", num_candidates, " and |V|=", num_votes)
            res = start_finding(seed, ELECTION_SYSTEM, num_candidates, type1, type2, num_votes)
            if res is not None:
                print("Found!")
                return True, update_row_data(row, res, direction)
        return False, row

    # having the same seed through the program's run 
    # might not be the best practice, but it helps in data collection
    seed = time.time_ns() 
    service = build('sheets', 'v4', credentials=get_credentials())
    sheet = service.spreadsheets()
    result = sheet.values().get(spreadsheetId=SPREADSHEET_ID, range=RANGE_NAME).execute()
    values = result.get('values', [])

    if not values:
        print('No data found; exiting.')
        exit()

    print("Starting on Spreadsheet %s" % ELECTION_SYSTEM)

    for i,row in enumerate(values):
        found = False
        row = expand_row(row)
        if len(row[LEFT_STATUS]) == 0:
            found, row = find_and_update(row[TYPE1], row[TYPE2], "LEFT")
        if len(row[RIGHT_STATUS]) == 0:
            found2, row = find_and_update(row[TYPE2], row[TYPE1], "RIGHT")
            found = found or found2
        if found:
            result = sheet.values().update(spreadsheetId=SPREADSHEET_ID, valueInputOption="RAW", range='%s!D%s:U%s' % (ELECTION_SYSTEM, *(i+START_ROW,)*2), \
            body={
                'values': [row[3:]]
            }).execute()                
            print(result)


if __name__ == '__main__':
    try:
        parser = argparse.ArgumentParser(description="Tool to find witnesses for separating control types")

        parser.add_argument("--election_system", choices=[
            "plurality", "two_nrv", "three_nrv", "four_nrv", "five_nrv",  "llull", "copeland", "schulze", "ranked_pairs", "fallback", "bucklin"\
        ], help="Election system")
        parser.add_argument("--min_num_candidates", type=int, help="Minimum number of candidates")
        parser.add_argument("--min_num_votes", type=int, help="Minimum number of random votes (picked with replacement)")
        parser.add_argument("--max_num_candidates", type=int, help="Maximum number of candidates")
        parser.add_argument("--max_num_votes", type=int, help="Maximum number of random votes (picked with replacement)")
        parser.add_argument("--start_row", type=int, help="Row to start with")
        parser.add_argument("--end_row", type=int, help="Row to end on")
        opt = parser.parse_args()

        if opt.election_system is not None:
            ELECTION_SYSTEM = opt.election_system
        if opt.min_num_candidates is not None:
            MIN_NUM_CANDIDATES = opt.min_num_candidates
        if opt.min_num_votes is not None:
            MIN_NUM_VOTES = opt.min_num_votes
        if opt.max_num_candidates is not None:
            MAX_NUM_CANDIDATES = opt.max_num_candidates
        if opt.max_num_votes is not None:
            MAX_NUM_VOTES = opt.max_num_votes
        if opt.start_row is not None:
            START_ROW = opt.start_row
        if opt.end_row is not None:
            END_ROW = opt.end_row

        main()

    except HttpError as err:
        print(err)
        exit()
