import os
import json
import re
from pyzotero import Zotero
from dotenv import load_dotenv
load_dotenv()

zot = Zotero(
    library_id = os.getenv("ZOTERO_USER_ID"),
    library_type = os.getenv("ZOTERO_LIBRARY_TYPE"),
    api_key = os.getenv("ZOTERO_API_KEY")
)

# The Library Collection ID for the "Digital Twin" collection in the Zotero library
dt_collection_id = "YD65L9PG"

# Create a mapping of Zotero item types to section names for the bibliography
section_mapping = {
    "journalArticle": "Journal Articles",
    "book": "Books and Book Sections",
    "bookSection": "Books and Book Sections",
    "thesis": "Books and Book Sections",
    "conferencePaper": "Conference Papers and Presentations",
    "presentation": "Conference Papers and Presentations",
    "report": "Reports and Preprints",
    "preprint": "Reports and Preprints",
    "podcast": "Other Publications",
    "newspaperArticle": "Other Publications",
    "webpage": "Other Publications",
    "magazineArticle": "Other Publications",
}

# Create a string of item types for the Zotero API query (excluding attachments and notes)
item_types = " || ".join(section_mapping.keys())

# Retrieve all items in the "Digital Twin" collection with the specified item types
dt_collection_items = zot.everything(zot.collection_items(dt_collection_id, itemType = item_types))
len(dt_collection_items)

# Count the number of items in each section
count = 0
for section in section_mapping.keys():
    zot.add_parameters(itemType = section)
    nitems = zot.num_collectionitems(dt_collection_id)
    count += nitems
    print(f"{section}: {nitems} items ({count} total)")


zot.add_parameters(itemType = item_types, sort = "date", direction = "desc", content = "bib", style = "apa", linkwrap = "1")
dt_collection_items = zot.everything(zot.collection_items(dt_collection_id))
print(dt_collection_items[0])

zot.add_parameters(itemType = item_types, sort = "date", direction = "desc", format = "json", include = "bib,citation,data", style = "apa", linkwrap = "1")
dt_collection_items = zot.everything(zot.collection_items(dt_collection_id))
print(json.dumps(dt_collection_items[0], indent=4))

zot.add_parameters(itemType = item_types, sort = "date", direction = "desc", format = "json", include = "bib,citation,data", style = "apa", linkwrap = "1")
dt_collection_items = zot.everything(zot.collection_items(dt_collection_id))
print(json.dumps(dt_collection_items[0], indent=4))


zot.add_parameters(itemType = item_types, sort = "date", direction = "desc", format = "json", include = "bib,citation,data,ris,bibtex", style = "apa", linkwrap = "1")
dt_collection_items = zot.everything(zot.collection_items(dt_collection_id))
print(json.dumps(dt_collection_items[0], indent=4))

zot.add_parameters(itemType = item_types, sort = "date", direction = "desc", format = "json", include = "bib,citation,data,ris,biblatex,csljson", style = "apa", linkwrap = "1")
dt_collection_items = zot.everything(zot.collection_items(dt_collection_id))
print(json.dumps(dt_collection_items[0], indent=4))


print(dt_collection_items[0]["ris"])
print(dt_collection_items[0]["bibtex"])
print(dt_collection_items[0]["biblatex"])
print(dt_collection_items[0]["csljson"])
print(json.dumps(dt_collection_items[0]["csljson"], indent=4))
