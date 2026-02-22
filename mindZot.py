# -*- coding: utf-8 -*-
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Project: MindZot - Mind Mapping for Zotero Library References
# Title: MindZot Main Class ----
# Author: Dr. Kostas Alexandridis, GISP
# Date: January 2026
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Import necessary libraries ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
import os
import sys
import datetime
from pathlib import Path
import json
import re
import logging
import unicodedata
from typing import Union, Optional, Dict, Any
from pyzotero import Zotero
import wmi
import pytz
import pandas as pd
import requests
from dotenv import load_dotenv
import arcpy
from arcpy import metadata as md
from arcgis.features import GeoAccessor, GeoSeriesAccessor

# Load environment variables from .env file
load_dotenv()


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Define the DualOutput class for logging ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
class DualOutput:
    """
    A class to duplicate console output to a log file.
    """
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Class initialization ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def __init__(self, filename: Optional[str] = None, meta: Optional[dict] = None):
        self._orig = None
        self._log = None
        self._filename = filename
        self._start_time = None
        self._end_time = None
        self._duration = None
        self._filetype = "log"  # Default filetype
        # Store optional project metadata so other methods can access it
        self.meta: Optional[dict] = meta
        self.project_name: Optional[str] = meta.get("name") if meta else None
        self.project_title: Optional[str] = meta.get("title") if meta else None
        self.project_version: Optional[float] = meta.get("version") if meta else None
        self.project_author: Optional[str] = meta.get("author") if meta else None

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Open log file ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def _open_log(self, meta: dict, filename: str):
        # From the filename, determine if it's a .log, .txt, or .md file
        if filename.endswith(".md"):
            self._filetype = "markdown"
        elif filename.endswith(".log") or filename.endswith(".txt"):
            self._filetype = "log"
        if meta is not None:
            self.project_name = meta.get("name")
            self.project_title = meta.get("title")
            self.project_version = meta.get("version")
            self.project_author = meta.get("author")
        # Open the log file in append mode in the tests directory
        path = os.path.join(os.getcwd(), "logs", os.path.basename(filename))
        # Ensure the directory exists
        os.makedirs(os.path.dirname(path), exist_ok = True)
        # If the file does not exist, open it and writh an initial line
        if not os.path.isfile(path):
            with open(path, "w", encoding="utf-8") as f:
                # If it is a markdown file, write the header as the meta.get("project_name")
                if self._filetype == "markdown":
                    f.write(f"# {self.project_name}\n- Title: {self.project_title}\n- Version: {self.project_version}\n- Author: {self.project_author}\n- Filename: **{os.path.basename(filename)}**\n")
                elif self._filetype == "log":
                    # Wtite the project name and title in uppercase
                    f.write(f"Project Name: {self.project_name.upper()}\nProject Title: {self.project_title.upper()}\nVersion: {self.project_version}\nAuthor: {self.project_author}\nFilename: {os.path.basename(filename)}\n\n")
        # Return the opened file object
        return open(path, "a", encoding="utf-8")

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Enable logging ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def enable(self, meta: Optional[dict] = None, filename: Optional[str] = None, replace: bool = False):
        logid = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        if self._orig is not None:
            return
        # Prefer provided meta, otherwise use stored meta
        if meta is not None:
            self.meta = meta
        # Determine the filetype based on the filename extension
        fn = filename or self._filename or "output.log"
        if fn.endswith(".md"):
            self._filetype = "markdown"
        elif fn.endswith(".log"):
            self._filetype = "log"
        elif fn.endswith(".txt"):
            self._filetype = "text"
        else:
            print("Warning: Unrecognized file extension. Defaulting to .log")
            self._filetype = "log"  # Default to log if no extension provided
            # Change filename to have .log extension
            fn = os.path.splitext(fn)[0] + ".log"
        self._orig = sys.stdout

        # If replace is requested, remove any existing file before opening
        if replace:
            try:
                path_to_remove = os.path.join(os.getcwd(), "logs", os.path.basename(fn))
                if os.path.isfile(path_to_remove):
                    os.remove(path_to_remove)
            except OSError:
                # If we cannot remove the file, continue and let _open_log handle errors
                pass

        self._log = self._open_log(meta, fn)
        sys.stdout = self
        self._start_time = datetime.datetime.now()

        if self._filetype == "markdown":
            print("----\n")
            print(f"\n> [!NOTE]\n> - Log ID: {logid}\n> - Date: {datetime.datetime.now().strftime('%B %d, %Y')}\n> - Logging started at {self._start_time.strftime('%m/%d/%Y %H:%M:%S')}\n")
        else:
            print(f"---- Start of log ID: {logid} ----")
            print(f"Date: {datetime.datetime.now().strftime('%B %d, %Y')}")
            print(f"Logging started at {self._start_time.strftime('%m/%d/%Y %H:%M:%S')}\n\n")

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Disable logging ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def disable(self):
        self._end_time = datetime.datetime.now()
        if self._filetype == "markdown":
            print(f"\n> [!NOTE]\n> - Logging ended at {self._end_time.strftime('%m/%d/%Y %H:%M:%S')}")
        else:
            print(f"\n\nLogging ended at {self._end_time.strftime('%m/%d/%Y %H:%M:%S')}")
        self._duration = self._end_time - self._start_time
        if self._duration.total_seconds() < 60:
            if self._filetype == "markdown":
                print(f"> - Elapsed Time: {self._duration.total_seconds():.0f} seconds\n")
                print("----\n")
            else:
                print(f"Elapsed Time: {self._duration.total_seconds():.0f} seconds")
                print("---- End of log ----\n")
        else:
            # Display time in days, hours, minutes and seconds
            days, remainder = divmod(self._duration.total_seconds(), 86400)
            hours, remainder = divmod(remainder, 3600)
            minutes, seconds = divmod(remainder, 60)
            # Only show non-zero values
            if days > 0:
                if self._filetype == "markdown":
                    print(f"> - Elapsed Time: {int(days)} days, {int(hours)} hours, {int(minutes)} minutes and {int(seconds)} seconds\n")
                    print("----\n")
                else:
                    print(f"Elapsed Time: {int(days)} days, {int(hours)} hours, {int(minutes)} minutes and {int(seconds)} seconds")
                    print("---- End of log ----\n")
            elif hours > 0:
                if self._filetype == "markdown":
                    print(f"> - Elapsed Time: {int(hours)} hours, {int(minutes)} minutes and {int(seconds)} seconds\n")
                    print("----\n")
                else:
                    print(f"Elapsed Time: {int(hours)} hours, {int(minutes)} minutes and {int(seconds)} seconds")
                    print("---- End of log ----\n")
            elif minutes > 0:
                if self._filetype == "markdown":
                    print(f"> - Elapsed Time: {int(minutes)} minutes and {int(seconds)} seconds\n")
                    print("----\n")
                else:
                    print(f"Elapsed Time: {int(minutes)} minutes and {int(seconds)} seconds")
                    print("---- End of log ----\n")
            else:
                if self._filetype == "markdown":
                    print(f"> - Elapsed Time: {int(seconds)} seconds\n")
                    print("----\n")
                else:
                    print(f"Elapsed Time: {int(seconds)} seconds")
                    print("---- End of log ----\n")
        
        if self._orig is None:
            return
        sys.stdout = self._orig
        try:
            if self._log:
                self._log.close()
        finally:
            self._orig = None
            self._log = None

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Context manager enter ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def __enter__(self):
        # Use stored metadata when entering context if available
        self.enable(meta=self.meta, filename=self._filename)
        return self

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Context manager exit ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def __exit__(self, exc_type, exc, tb):
        self.disable()

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Write output ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def write(self, message):
        if self._orig:
            self._orig.write(message)
        if self._log:
            try:
                self._log.write(message)
            except (OSError, UnicodeEncodeError):
                # Ignore known I/O/encoding errors when writing to the log; allow other exceptions to propagate
                pass

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Flush output ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def flush(self):
        if self._orig:
            self._orig.flush()
        if self._log:
            try:
                self._log.flush()
            except OSError:
                # Ignore known I/O errors when flushing the log; allow other exceptions to propagate
                pass


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Define the MindZot class ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
class MindZot:
    """
    A class containing functions and methods for the MindZot project.
    Attributes:
        None
    Methods:
        project_metadata(part: int, version: float, silent: bool = False) -> dict:
            Generates project metadata for the MindZot data processing project.
        project_directories(silent: bool = False) -> dict:
            Generates project directories for the MindZot data processing project.
    Returns:
        None
    Raises:
        None
    Examples:
        >>> metadata = project_metadata(1, 1)
        >>> prj_dirs = project_directories()
    Notes:
        This class is used to generate project metadata and directories for the MindZot project.
    """

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Class initialization ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def __init__(self, part: int, version: float):
        """
        Initializes the MindZot class.
        """
        # Create a DualOutput instance for logging
        self.logger = DualOutput()
        
        # Set the part and version
        self.part = part
        self.version = version

        # Set the base path and data date
        self.base_path = os.getcwd()
        self.data_date = datetime.datetime.now().strftime("%B %Y")

        # Create an prj_meta variable calling the function using the part and version variables from the initialization
        self.prj_meta = self.project_metadata(silent = False)

        # Create an prj_dir variable calling the function using the part and version variables from the initialization
        self.prj_dirs = self.project_directories(silent = False)

        # Attach project directories to logger so it's available to all logger methods
        try:
            self.logger.meta = self.prj_dirs
        except AttributeError:
            # Logger does not support 'meta' attribute; ignore safely
            pass

        # Set the Spatial Reference to Web Mercator
        self.sr = arcpy.SpatialReference(3857)  # Web Mercator

        # Load the codebook
        #self.cb_path = os.path.join(self.prj_dirs["codebook"], "cb.json")
        #self.cb, self.df_cb = self.load_cb(silent = False)
        

    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Project metadata ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def project_metadata(self, silent: bool = False) -> dict:
        """
        Function to generate project metadata for the MindZot data processing project.
        Args:
            silent (bool, optional): Whether to print the metadata information. Defaults to False.
        Returns:
            prj_meta (dict): A dictionary containing the project metadata.
        Raises:
            ValueError: If part is not an integer, or if version is not numeric.
        Example:
            >>> metadata = project_metadata(1, 1)
        Notes:
            The project_metadata function is used to generate project metadata for the MindZot data processing project.
        """

        # Match the part to a specific step and description (with default case)
        match self.part:
            case 1:
                step = "Part 1: Raw Data Processing"
                desc = "Importing the raw data files and perform initial geocoding"
            case 2:
                step = "Part 2: Imported Data Geocoding"
                desc = "Geocoding the imported data and preparing it for GIS processing."
            case 3:
                step = "Part 3: GIS Data Processing"
                desc = "GIS Geoprocessing and formatting of the OCUP data."
            case 4:
                step = "Part 4: GIS Map Processing"
                desc = "Creating maps and visualizations of the OCUP data."
            case 5:
                step = "Part 5: GIS Data Sharing"
                desc = "Exporting and sharing the GIS data to ArcGIS Online."
            case _:
                step = "Part 0: General Data Processing"
                desc = "General data processing and analysis (default)."

        # Import the mindZot_metadata json file
        metadata_file = os.path.join(os.getcwd(), "metadata", "mindZot_metadata.json")
        if not os.path.exists(metadata_file):
            raise FileNotFoundError(f"Metadata file not found: {metadata_file}")
        
        # Load the metadata file
        with open(metadata_file, "r", encoding = "utf-8") as f:
            prj_meta = json.load(f)

        # Set the metadata date as the current date
        current_date = datetime.date.today()
        prj_meta["date"] = current_date.strftime("%Y-%m-%d")

        # Set the metadata version:
        prj_meta["version"] = self.version

        # Export the metadata dictionary to a JSON file and replace the existing one
        with open(metadata_file, 'w', encoding = "utf-8") as f:
            json.dump(prj_meta, f, indent = 4)

        # Print the project metadata if silent is False
        if not silent:
            print(f"{prj_meta['title']} ({prj_meta['name']})")
            print(f"- {step}")
            print(f"- Description: {desc}")
            print(f"- Date: {prj_meta['date']}")
            print(f"- Version: {prj_meta['version']}")

        # Return the project metadata dictionary
        return prj_meta


    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Project directories ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def project_directories(self, silent: bool = False) -> dict:
        """
        Function to generate project directories for the MindZot data processing project.
        Args:
            silent (bool, optional): Whether to print the project directories. Defaults to False.
        Returns:
            prj_dirs (dict): A dictionary containing the project directories.
        Raises:
            None
        Example:
            >>> prj_dirs = projectDirectories("/path/to/project")
        Notes:
            The project_directories function is used to generate project directories for the MindZot data processing project.
        """
        prj_dirs = {
            "root": self.base_path,
            "admin": os.path.join(self.base_path, "admin"),
            "analysis": os.path.join(self.base_path, "analysis"),
            "codebook": os.path.join(self.base_path, "codebook"),
            "data": os.path.join(self.base_path, "data"),
            "data_archived": os.path.join(self.base_path, "data", "archived"),
            "data_processed": os.path.join(self.base_path, "data", "processed"),
            "data_raw": os.path.join(self.base_path, "data", "raw"),
            "documentation": os.path.join(self.base_path, "documentation"),
            "gis": os.path.join(self.base_path, "gis"),
            "gis_archived": os.path.join(self.base_path, "gis", "archived"),
            "gis_layers": os.path.join(self.base_path, "gis", "layers"),
            "gis_layers_templates": os.path.join(self.base_path, "gis", "layers", "templates"),
            "gis_layouts": os.path.join(self.base_path, "gis", "layouts"),
            "gis_maps": os.path.join(self.base_path, "gis", "maps"),
            "gis_styles": os.path.join(self.base_path, "gis", "styles"),
            "gis_folder": os.path.join(self.base_path, "gis", "FOLDER_NAME"),
            "gis_folder_aprx": os.path.join(self.base_path, "gis", "FOLDER_NAME", "FOLDER_NAME.aprx"),
            "gis_folder_gdb": os.path.join(self.base_path, "gis", "FOLDER_NAME", "FOLDER_NAME.gdb"),
            "gis_supporting_gdb": os.path.join(self.base_path, "gis", "supporting.gdb"),
            "graphics": os.path.join(self.base_path, "graphics"),
            "logs": os.path.join(self.base_path, "logs"),
            "metadata": os.path.join(self.base_path, "metadata"),
            "metadata_archived": os.path.join(self.base_path, "metadata", "archived"),
            "notebooks": os.path.join(self.base_path, "notebooks"),
            "notebooks_archived": os.path.join(self.base_path, "notebooks", "archived"),
            "scripts": os.path.join(self.base_path, "scripts"),
            "scripts_archived": os.path.join(self.base_path, "scripts", "archived"),
            "tests": os.path.join(self.base_path, "tests")  
        }
        # Print the project directories
        if not silent:
            print("Project Directories:")
            for key, value in prj_dirs.items():
                print(f"- {key}: {value}")
        # Return the project directories
        return prj_dirs


    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Obtain Keywords from Zotero Tags ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def get_tags(self, tags) -> str:
        """
        This function takes a list of tags and returns a comma-separated list of lowercase keywords. If there are no keywords, it returns an empty string.
        Args:
            tags (list): A list of tags.
        Returns:
            keywords (str): A comma-separated list of lowercase keywords.
        Raises:
            None
        Example:
            >>> tags = [{"tag": "alexandridis"}, {"tag": "unread"}]
            >>> keywords = get_tags(tags)
        Notes:
            - The function excludes certain tags that are not relevant for the bibliography, such as "alexandridis", "unread", and "no doi".
        """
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
        
        # Return a comma-separated list of lowercase keywords
        return ", ".join(keywords)


    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Create collection dictionary from Zotero library ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def collection_dictionary(self) -> Dict[str, list]:
        """
        This function retrieves all items from the "Digital Twin" collection in the Zotero library, organizes them by item type, and returns a dictionary where the keys are the section names for the bibliography and the values are lists of bibliographic entries for each section. The bibliographic entries include the formatted citation, keywords, and abstract for each item. The function also prints the number of items in each section of the bibliography.
        Args:
            None
        Returns:
            collection_dict (dict): A dictionary where the keys are the section names for the bibliography and the values are lists of bibliographic entries for each section. The bibliographic entries include the formatted citation, keywords, and abstract for each item.
        Raises:
            None
        Example:
            >>> collection_dict = collection_dictionary()
        Notes:
            - The function uses the Zotero API to retrieve items from the "Digital Twin" collection, and requires authentication using environment variables for the Zotero user ID, library type, and API key.
            - The function organizes the items into sections based on their item types, and formats the bibliographic entries using the APA citation style.
        """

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

        # Create a string of item types for the Zotero API query (excluding attachments and notes)
        item_types = " || ".join(section_mapping.keys())

        # The Library Collection ID for the "Digital Twin" collection in the Zotero library
        dt_collection_id = "YD65L9PG"

        # Initialize the Zotero API client using environment variables for authentication
        zot = Zotero(
            library_id = os.getenv("ZOTERO_USER_ID"),
            library_type = os.getenv("ZOTERO_LIBRARY_TYPE"),
            api_key = os.getenv("ZOTERO_API_KEY")
        )

        # Create a dictionary to store the item types and their corresponding section names for the bibliography
        items_dict = {}
        for item_type in zot.item_types():
            items_dict[item_type["itemType"]] = {"name": item_type["localized"], "group": section_mapping[item_type["itemType"]]}

        # Retrieve all items in the "Digital Twin" collection with the specified item types
        zot.add_parameters(itemType = item_types, sort = "date", direction = "desc", format = "json", include = "bib,citation,data,ris,biblatex,csljson", style = "apa", linkwrap = "1")
        dt_collection_items = zot.everything(zot.collection_items(dt_collection_id))
        # print(json.dumps(dt_collection_items[0], indent=4))


        # Get the list of unique section_mapping values for the items in the collection
        unique_sections = set()
        for item in dt_collection_items:
            item_type = item["data"]["itemType"]
            unique_sections.add(section_mapping[item_type])

        # Create a dictionary to store the items in each section of the bibliography
        collection_dict = {section: [] for section in unique_sections}

        # Loop through the items in the collection and add the formatted citation, keywords, and abstract for each item to the corresponding section in the collection_dict
        for item in dt_collection_items:
            item_type = item.get("data", {}).get("itemType", "")
            item_bib = item.get("bib", "")
            item_tags = self.get_tags(item.get("data", {}).get("tags", []))
            item_abstract = item.get("data", {}).get("abstractNote", "")
            item_combined = f"{item_bib}\n\n<details><ul><li><strong>Keywords</strong>: {item_tags}</li><li>\n\n<strong>Abstract</strong>: {item_abstract}</li></ul></details>"
            collection_dict[items_dict[item_type]["group"]].append(item_combined)

        section_order = ["Journal Articles", "Books and Book Sections", "Conference Papers and Presentations", "Reports and Preprints", "Other Publications", "Legal and Legislative Documents", "Media and Artworks", "Datasets and Software", "Communications and Correspondence"]

        # Reorder the collection_dict based on the specified section order
        collection_dict = {section: collection_dict[section] for section in section_order if section in collection_dict}

        # Remove any sections that have no items
        collection_dict = {section: items for section, items in collection_dict.items() if len(items) > 0}

        # Print the number of items in each section of the bibliography
        for section, items in collection_dict.items():
            print(f"{section}: {len(items)} items")
            
        # Return the collection_dict
        return collection_dict


    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    ## fx: Generate markdown file for bibliography ----
    #~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
    def collection_to_markdown(self, collection_dict):
        """
        This function takes a dictionary of bibliography entries organized by section and generates a markdown file for the bibliography. The markdown file includes a title, an introduction, a table of contents, and sections for each type of publication with the corresponding bibliography entries. The function also includes links to the Zotero library and contact information for accessing the library.
        Args:
            collection_dict (dict): A dictionary where the keys are the section names for the bibliography and the values are lists of bibliographic entries for each section. The bibliographic entries include the formatted citation, keywords, and abstract for each item.
        Returns:
            None
        Raises:
            None
        Example:
            >>> collection_to_markdown(collection_dict)
        Notes:
            - The function generates a markdown file named "DigitalTwinBibliography.md" in the current working directory. The markdown file is formatted with headings, lists, and links to create a structured bibliography. The function also includes a timestamp for when the bibliography was last updated.
        """

        # Generate the markdown file for the bibliography
        with open("DigitalTwinBibliography.md", "w", encoding = "utf-8") as f:
            # Write the title and introduction for the bibliography
            f.write("# 🧊 Digital Twin Bibliography\n\n")
            f.write("This bibliography is generated from the [DTC-ARWG Zotero library](https://www.zotero.org/groups/6094549/dtc-arwg_library/library), and is organized by publication type. The number of entries in each section is indicated in parentheses next to the section title. The bibliographic entries in each section are sorted by year in descending order.\n\n")
            f.write("**Note**: This bibliography is automatically generated from the DTC-ARWG Zotero library, and may not be comprehensive or up-to-date. Please refer to the group library for the most current and complete list of publications. Full-text and/or PDF versions of the publications may be available in the library from the link above. If you need access to the DTC-ARWG Zotero library, please contact [📧 Dr. Kostas Alexandridis](mailto:ktalexan@outlook.com) or [📧 Dr. Soheil Sabri](mailto:soheil.sabri@ucf.edu) with your email to be added to the library members.\n\n")
            f.write(f"**Last updated**: {pd.Timestamp.now().strftime('%B %d, %Y')}\n\n")
            f.write("## 🗄️ Table of Contents <a id='toc'></a>\n\n")

            # Write the table of contents for the bibliography
            for section, section_items in collection_dict.items():
                if len(section_items) == 0:
                    continue
                f.write(f"- [{section}](#-{section.lower().replace(' ', '-')}) ({len(section_items)} entries)\n")
            f.write("\n")
            f.write("---\n\n")

            # Write the sections for each type of publication with the corresponding bibliography entries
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
        
        print("Markdown file 'DigitalTwinBibliography.md' has been generated successfully.")


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# Main ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
if __name__ == "__main__":
    pass


#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
# End of Script ----
#~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
