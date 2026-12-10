#!/usr/bin/env bash
# Executes the two proposals left open on the version 1 contract in June 2026
# (a warning and a restriction). Anyone may call executeProposal. Run on
# 10 December 2026; the receipts are in transactions.csv in this folder.
# Uses the helpers and the key file of deployment/v2.
LOG="$(cd "$(dirname "$0")" && pwd)/transactions.csv"
source "$(dirname "$0")/../v2/common.sh"
V1=0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD
send v1 1 "v1 execute proposal 1 (warning)" "$PK_A" "$V1" "executeProposal(uint256)" 1
send v1 2 "v1 execute proposal 2 (restriction)" "$PK_A" "$V1" "executeProposal(uint256)" 2
