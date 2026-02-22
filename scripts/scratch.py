import os
import json
import datetime
import re
from pyzotero import Zotero
import pandas as pd
from dotenv import load_dotenv
load_dotenv()
from mindZot import MindZot



mz = MindZot(part = 1, version = 2026.1)

collection_dict = mz.collection_dictionary()
# print(json.dumps(collection_dict, indent=4))

mz.collection_to_markdown(collection_dict)
