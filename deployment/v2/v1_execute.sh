#!/usr/bin/env bash
# Optional: execute the two proposals left open on the version 1 contract in
# June 2026 (a warning and a restriction). Anyone may call executeProposal.
source "$(dirname "$0")/common.sh"
V1=0x7f09e59FEd0d80be8A093065C60A98B5C6BFd2dD
send v1 1 "v1 execute proposal 1 (warning)" "$PK_A" "$V1" "executeProposal(uint256)" 1
send v1 2 "v1 execute proposal 2 (restriction)" "$PK_A" "$V1" "executeProposal(uint256)" 2
