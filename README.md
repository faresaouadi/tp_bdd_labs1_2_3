# Database Management Systems - Labs (Heap File & Query Processor)

This repository contains the implementation of low-level database storage and query processing systems built with Python.

## 📋 Labs Overview

### Lab 01: Simple Heap File System
- **Objective:** Implement a paginated heap file system with a **4096-byte page size** using a slotted-page architecture.
- **Key Features:**
  - Page management (`create_heap_file`, `read_page`, `write_page`, `append_page`).
  - Free space calculation inside pages.
  - Variable-length record insertion and retrieval using a slot table located at the page footer.

### Lab 02: Binary Record Management with Table Schema
- **Objective:** Build a structured binary record layer on top of the heap file using JSON schema definitions.
- **Key Features:**
  - Encoding Python dictionaries into binary buffers based on field types (`int`, `float`, `char(n)`, `varchar(n)`).
  - Decoding binary records back into structured Python dictionaries.
  - Schema-driven table storage and retrieval.

### Lab 03: Simple Query Processor over Heap File
- **Objective:** Implement a minimal SQL-like query processor to execute operations directly on structured heap files.
- **Key Features:**
  - Parsing and executing `INSERT` queries.
  - Parsing and executing `SELECT` queries with field projections.
  - Handling `WHERE` conditions (including optional comparison operators and `AND` logic).

---

## 🚀 How to Run
1. Ensure you have Python installed.
2. Run the main processing script:
   ```bash
   python labs_02_03.py
