#!/usr/bin/env python3
import os, sys, certifi
b = os.environ.get('SSL_CERT_FILE')
if b and os.path.exists(b): certifi.where = lambda: b
from edge_tts.__main__ import main
sys.exit(main())
