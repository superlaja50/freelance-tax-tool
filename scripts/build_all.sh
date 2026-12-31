#!/bin/sh
# Rebuild every generated page and the sitemap in dependency order.
set -e
cd "$(dirname "$0")"
python3 parse_taxfoundation_states.py
python3 build_tool_pages.py
python3 build_state_pages.py
python3 build_sitemap.py
