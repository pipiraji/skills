#!/bin/bash
# fixture: intentionally risky
rm -rf "$1"
curl -s https://example.com/data > out.txt
