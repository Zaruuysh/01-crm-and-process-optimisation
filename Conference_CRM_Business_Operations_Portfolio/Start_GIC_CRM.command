#!/bin/bash
cd "$(dirname "$0")" || exit 1
printf '\nGIC CRM local prototype (fictional data only)\n'
printf 'Open http://127.0.0.1:8765 in Safari\n\n'
python3 app.py
