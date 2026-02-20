# -*- coding: utf-8 -*-
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Project: MindZot - Mind Mapping for Zotero Library References
# Part 1: Constructing MindZot Bibliography from Zotero Library ----
# Author: Dr. Kostas Alexandridis, GISP
# Version: 2026.1, Date: February 2026
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("Constructing the MindZot bibliography from the Zotero library...")


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# 1. Import necessary libraries ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("\n1. Import necessary libraries")

import os
import datetime
import re
from dotenv import load_dotenv # Load environment variables from .env file. See: https://pypi.org/project/python-dotenv/
from pyzotero import Zotero # Zotero API client library. See: https://pyzotero.readthedocs.io/en/latest/
import pandas as pd
load_dotenv()

# Note: In order to use the dotenv library, you need to create a .env file in the root directory of this project, and add the following lines to the .env file with your Zotero API credentials (you can generate an API key from your Zotero account Settings>Security, where you can also find your user ID):
# ZOTERO_API_KEY = your_api_key_here
# ZOTERO_USER_ID = your_user_id_here
# ZOTERO_LIBRARY_ID = your_library_id_here (it is on the URL of the library)
# ZOTERO_LIBRARY_TYPE = "user" # or "group" if you are using a group library
# ZOTERO_LIBRARY_NAME = "dtc-arwg_library"


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# 2. Define helper functions ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("\n2. Define helper functions")


## Fx: Obtain Year ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Using the re library, extract the year from the date field, and create a new column in the data frame for the year
def get_year(date):
    match = re.search(r'\d{4}', date)
    if match:
        return int(match.group())
    else:
        return None


## Fx: Obtain Authors and Editors ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Using the creators field, extract the authors and editors, and create a new column in the data frame for the authors and editors. The authors and editors should be formatted as "Last Name, Initials" for each author/editor, and separated by a semicolon if there are both authors and editors. If there are only authors or only editors, just return the list of authors or editors without the semicolon. If there are no authors or editors, return an empty string.
def get_authors(creators):
    authors = []
    editors = []
    for creator in creators:
        if creator["creatorType"] == "author":
            # Get the last name, and the initials of the first name (if available) for each author, and join them with a comma and space
            # Get the last name if the lastName and firstName if fields are available, and join them with a comma and space. If the first name is not available, just return the last name. If none of the fields are available, get the name field if available, and return it as is. If none of the fields are available, return an empty string. 
            last_name = creator.get("lastName", "")
            first_name = creator.get("firstName", "")
            initials = "".join([name[0] for name in first_name.split()]) if first_name else ""
            author_name = f"{last_name}, {initials}" if initials else last_name
            if not author_name:
                author_name = creator.get("name", "")
            authors.append(author_name)
        if creator["creatorType"] == "editor":
            # Get the last name, and the initials of the first name (if available) for each editor, and join them with a comma and space
            last_name = creator.get("lastName", "")
            first_name = creator.get("firstName", "")
            initials = ".".join([name[0] for name in first_name.split()]) if first_name else ""
            editor_name = f"{last_name}, {initials}" if initials else last_name
            # editor_name = f"{last_name}, {initials} (Ed.)" if initials else f"{last_name} (Ed.)"
            if not editor_name:
                editor_name = creator.get("name", "")
            editors.append(editor_name)
    if authors and editors:
        return f"{', '.join(authors)}; {', '.join(editors) + ' (eds.)'}"
    elif authors:
        return f"{', '.join(authors)}"
    elif editors:
        return f"{', '.join(editors) + ' (eds.)'}"
    else:
        return ""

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


## Fx: Construct Bibliographic Entry ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Construct a bibliographic entry for each item in the data frame, based on the item type and the available information.
def construct_bib_entry(row):
    if row["itemType"] == "journalArticle":
        return f"{row['authors']} ({row['year']}). {row['title']}. *{row['publicationTitle']}, {row['volume']}({row['issue']}): {row['pages']}*. [{row['url']}]({row['url']})"
    elif row["itemType"] in ["book", "bookSection"]:
        return f"{row['authors']} ({row['year']}). {row['title']}. *{row['publisher']}*. [{row['url']}]({row['url']})"
    elif row["itemType"] == "conferencePaper":
        return f"{row['authors']} ({row['year']}). {row['title']}. *{row['proceedingsTitle']}* (pp. {row['pages']}). [{row['url']}]({row['url']})"
    elif row["itemType"] == "presentation":
        return f"{row['authors']} ({row['year']}). {row['title']}. Presented at {row['eventPlace']}. [{row['url']}]({row['url']})"
    elif row["itemType"] == "report":
        return f"{row['authors']} ({row['year']}). {row['title']}. *{row['reportType']}, {row['reportNumber']}*. {row['institution']}. [{row['url']}]({row['url']})"
    else:
        return f"{row['authors']} ({row['year']}). {row['title']}."



#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# 3. Basic Definitions ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("\nBasic Definitions\n")


## Mapping of Zotero Item Types to Section Names ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Create a mapping of Zotero item types to section names for the bibliography
section_mapping = {
    "journalArticle": "Journal Articles",
    "book": "Books and Book Sections",
    "bookSection": "Books and Book Sections",
    "thesis": "Books and Book Sections",
    "conferencePaper": "Conference Papers and Presentations",
    "presentation": "Conference Papers and Presentations",
    "report": "Reports and Preprints",
    "podcast": "Other Publications",
    "newspaperArticle": "Other Publications",
    "webpage": "Other Publications",
    "magazineArticle": "Other Publications",
}

## Initialize Zotero API Client ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Initialize the Zotero API client with the library ID, library type, and API key from the environment variables
zot = Zotero(
    library_id = os.getenv("ZOTERO_LIBRARY_ID"),
    library_type = os.getenv("ZOTERO_LIBRARY_TYPE"),
    api_key = os.getenv("ZOTERO_API_KEY")
    )


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# 4. Construct the bibliography data frame from the Zotero library ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("\n4. Construct the bibliography data frame from the Zotero library")


## Get Items from Zotero Library ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Get all items from the Zotero library, and create a data frame from the items
bbl = [t["data"] for t in zot.everything(zot.top())]


## Extract Year, Authors, Keywords, and Section to a Data Frame ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Create a data frame from the items, and extract the year, authors, keywords, and section for each item using the functions defined above
df_bbl = pd.DataFrame(bbl)
df_bbl["year"] = df_bbl["date"].apply(get_year)
df_bbl["authors"] = df_bbl["creators"].apply(get_authors)
df_bbl["keywords"] = df_bbl["tags"].apply(get_tags)
df_bbl["section"] = df_bbl["itemType"].apply(lambda x: section_mapping.get(x, "Other Publications"))


## Select Columns of Interest ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Select only the columns of interest from the data frame, and order them in the same way as in the list below
cols = ["key", "itemType", "section", "year", "authors", "title", "bookTitle", "proceedingsTitle", "abstractNote", "date", "publicationTitle", "conferenceName", "publisher", "place", "eventPlace", "reportNumber", "reportType", "institution", "thesisType", "university", "volume", "issue", "pages", "numPages", "DOI", "ISBN", "url", "keywords"]

# select only the columns of interest from the data frame, and order them in the same way as in the list above
df_bbl = df_bbl[cols]


## Construct Bibliographic Entry ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Apply the function to the data frame to create a new column for the bibliographic entry
df_bbl["bib_entry"] = df_bbl.apply(construct_bib_entry, axis=1)

# Sort the data frame by year in descending order, and then by section in the order defined in the section mapping. Reset the index of the data frame after sorting.
section_order = ["Journal Articles", "Books and Book Sections", "Conference Papers and Presentations", "Reports and Preprints", "Other Publications"]
df_bbl["section"] = pd.Categorical(df_bbl["section"], categories = section_order, ordered = True)
df_bbl = df_bbl.sort_values(by=["year", "section"], ascending = [False, True])
df_bbl = df_bbl.reset_index(drop = True)


## Generate a markdown file for the bibliography ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Write the bibliography to a markdown file, organized by section, and with a table of contents at the top. The table of contents should link to each section in the bibliography, and indicate the number of entries in each section. Each bibliographic entry should include the keywords and abstract for the publication, if available. Add a horizontal line after each entry for better readability.
with open("DigitalTwinBibliography.md", "w", encoding = "utf-8") as f:
    f.write("# 🧊 Digital Twin Bibliography\n\n")
    f.write("This bibliography is generated from the [DTC-ARWG Zotero library](https://www.zotero.org/groups/6094549/dtc-arwg_library/library), and is organized by publication type. The number of entries in each section is indicated in parentheses next to the section title. The bibliographic entries in each section are sorted by year in descending order.\n\n")
    f.write("**Note**: This bibliography is automatically generated from the DTC-ARWG Zotero library, and may not be comprehensive or up-to-date. Please refer to the group library for the most current and complete list of publications. Full-text and/or PDF versions of the publications may be available in the library from the link above. If you need access to the DTC-ARWG Zotero library, please contact [📧 Dr. Kostas Alexandridis](mailto:ktalexan@outlook.com) or [📧 Dr. Soheil Sabri](mailto:soheil.sabri@ucf.edu) with your email to be added to the library members.\n\n")
    f.write(f"**Last updated**: {pd.Timestamp.now().strftime('%B %d, %Y')}\n\n")
    f.write("## 🗄️ Table of Contents <a id='toc'></a>\n\n")
    for section in section_order:
        f.write(f"- [{section}](#-{section.lower().replace(' ', '-')}) ({df_bbl[df_bbl['section'] == section].shape[0]} entries)\n")
    f.write("\n")
    f.write("---\n\n")

    for section in section_order:
        f.write(f"## 📖 {section}\n\n")
        counter = 1
        for index, row in df_bbl[df_bbl["section"] == section].iterrows():
            f.write(f"{counter}. {row['bib_entry']}<br>")
            f.write("<details>")
            f.write(f"<ul><li><strong>Abstract</strong>: {row['abstractNote']}</li>")
            f.write(f"<li><strong>Keywords</strong>: *{row['keywords']}*</li></ul>")
            f.write("</details>\n\n")
            # add a div right with a link to return to the table of contents
            counter += 1
        f.write("[⬅️ Back to Contents](#toc)\n\n")
        # Add a horizontal line after each entry
        f.write("---\n\n")


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# End of Script ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
print("\nLast Execution:", datetime.datetime.now().strftime("%Y-%m-%d"))
print("End of Script")
