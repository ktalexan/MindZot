import os
import json
import datetime
import re
from pyzotero import Zotero
import pandas as pd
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
    "manuscript": "Reports and Preprints",
    "bill": "Legal and Legislative Documents",
    "case": "Legal and Legislative Documents",
    "hearing": "Legal and Legislative Documents",
    "patent": "Legal and Legislative Documents",
    "standard": "Legal and Legislative Documents",
    "statute": "Legal and Legislative Documents",
    "podcast": "Other Publications",
    "blogPost": "Other Publications",
    "newspaperArticle": "Other Publications",
    "webpage": "Other Publications",
    "magazineArticle": "Other Publications",
    "encyclopediaArticle": "Other Publications",
    "document": "Other Publications",
    "forumPost": "Other Publications",
    "artwork": "Media and Artworks",
    "audioRecording": "Media and Artworks",
    "radioBroadcast": "Media and Artworks",
    "tvBroadcast": "Media and Artworks",
    "videoRecording": "Media and Artworks",
    "film": "Media and Artworks",
    "map": "Media and Artworks",
    "dataset": "Datasets and Software",
    "computerProgram": "Datasets and Software",
    "dictionaryEntry": "Datasets and Software",
    "email": "Communications and Correspondence",
    "instantMessage": "Communications and Correspondence",
    "interview": "Communications and Correspondence",
    "letter": "Communications and Correspondence",
    "note": "Communications and Correspondence"
}

items_dict = {}
for item_type in zot.item_types():
    items_dict[item_type["itemType"]] = {"name": item_type["localized"], "group": section_mapping[item_type["itemType"]]}

# Create a string of item types for the Zotero API query (excluding attachments and notes)
item_types = " || ".join(section_mapping.keys())

# Retrieve all items in the "Digital Twin" collection with the specified item types
zot.add_parameters(itemType = item_types, sort = "date", direction = "desc", format = "json", include = "bib,citation,data,ris,biblatex,csljson", style = "apa", linkwrap = "1")
dt_collection_items = zot.everything(zot.collection_items(dt_collection_id))
print(json.dumps(dt_collection_items[0], indent=4))

# print(dt_collection_items[0]["bib"])
# print(dt_collection_items[0]["ris"])
# print(dt_collection_items[0]["bibtex"])
# print(dt_collection_items[0]["biblatex"])
# print(dt_collection_items[0]["csljson"])
# print(json.dumps(dt_collection_items[0]["csljson"], indent=4))

## Fx: Obtain Keywords ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Using the tags field, extract the keywords, and create a new column in the data frame for the keywords. The keywords should be formatted as a comma-separated list of lowercase keywords. If there are no keywords, return an empty string.
def get_tags(tags):
    keywords = []
    for tag in tags:
        excluded = ["alexandridis", "unread", "no doi", "to read", "read later", "to read later", "to read soon", "to read soon", "to read next", "to read next", "to read eventually", "to read eventually", "to read maybe", "to read maybe"]
        # if any of the excluded tags are part of the tag, skip it
        if any(excluded_tag in tag["tag"].lower() for excluded_tag in excluded):
            continue
        else:
            # Convert the tag to lowercase
            tag_lower = tag["tag"].lower()
            keywords.append(tag_lower) 
    return ", ".join(keywords)



collection_dict = {}
# Get the list of unique section_mapping values for the items in the collection
unique_sections = set()
for item in dt_collection_items:
    item_type = item["data"]["itemType"]
    unique_sections.add(section_mapping[item_type])
# Add the unique sections as keys to the collection_dict with empty lists as values
for section in unique_sections:
    collection_dict[section] = []
for item in dt_collection_items:
    item_type = item["data"]["itemType"]
    item_bib = item["bib"]
    item_tags = get_tags(item["data"]["tags"])
    item_abstract = item["data"]["abstractNote"]
    item_combined = f"{item_bib}\n\n<details><ul><li><strong>Keywords</strong>: {item_tags}</li><li>\n\n<strong>Abstract</strong>: {item_abstract}</li></ul></details>"
    collection_dict[items_dict[item_type]["group"]].append(item_combined)

section_order = ["Journal Articles", "Books and Book Sections", "Conference Papers and Presentations", "Reports and Preprints", "Other Publications", "Legal and Legislative Documents", "Media and Artworks", "Datasets and Software", "Communications and Correspondence"]

# Reorder the collection_dict based on the specified section order
collection_dict = {section: collection_dict[section] for section in section_order if section in collection_dict}


with open("DigitalTwinBibliography.md", "w", encoding = "utf-8") as f:
    f.write("# 🧊 Digital Twin Bibliography\n\n")
    f.write("This bibliography is generated from the [DTC-ARWG Zotero library](https://www.zotero.org/groups/6094549/dtc-arwg_library/library), and is organized by publication type. The number of entries in each section is indicated in parentheses next to the section title. The bibliographic entries in each section are sorted by year in descending order.\n\n")
    f.write("**Note**: This bibliography is automatically generated from the DTC-ARWG Zotero library, and may not be comprehensive or up-to-date. Please refer to the group library for the most current and complete list of publications. Full-text and/or PDF versions of the publications may be available in the library from the link above. If you need access to the DTC-ARWG Zotero library, please contact [📧 Dr. Kostas Alexandridis](mailto:ktalexan@outlook.com) or [📧 Dr. Soheil Sabri](mailto:soheil.sabri@ucf.edu) with your email to be added to the library members.\n\n")
    f.write(f"**Last updated**: {pd.Timestamp.now().strftime('%B %d, %Y')}\n\n")
    f.write("## 🗄️ Table of Contents <a id='toc'></a>\n\n")
    for section, section_items in collection_dict.items():
        if len(section_items) == 0:
            continue
        f.write(f"- [{section}](#-{section.lower().replace(' ', '-')}) ({len(section_items)} entries)\n")
    f.write("\n")
    f.write("---\n\n")
    
    for section, section_items in collection_dict.items():
        if len(section_items) == 0:
            continue
        f.write(f"## 📖 {section}\n\n")
        f.write(f"<ol>\n")
        for item in section_items:
            f.write(f"<li>{item}</li>\n")
        f.write("</ol>\n\n")
        f.write("[⬅️ Back to Contents](#toc)\n\n")
        # Add a horizontal line after each entry
        f.write("---\n\n")
