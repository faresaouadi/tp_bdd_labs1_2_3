import os
import struct

PAGE_SIZE = 4096


def create_heap_file(file_name):
    with open(file_name, 'wb') as f:
        pass


def read_page(file_name, page_number):
    file_size = os.path.getsize(file_name)
    last_page_number = file_size // PAGE_SIZE - 1
    
    if page_number > last_page_number or page_number < 0:
        raise ValueError(f"Page {page_number} does not exist in the file.")

    with open(file_name, 'rb') as f:
        f.seek(page_number * PAGE_SIZE)
        page_data = f.read(PAGE_SIZE)
    return page_data


def append_page(file_name, page_data):
    if len(page_data) != PAGE_SIZE:
        raise ValueError(f"Page data must be exactly {PAGE_SIZE} bytes.")
    
    with open(file_name, 'ab') as f:
        f.write(page_data)


def write_page(file_name, page_number, page_data):
    file_size = os.path.getsize(file_name)
    last_page_number = file_size // PAGE_SIZE - 1
    
    if page_number > last_page_number or page_number < 0:
        raise ValueError(f"Page {page_number} does not exist in the file.")
    if len(page_data) != PAGE_SIZE:
        raise ValueError(f"Data must be exactly {PAGE_SIZE} bytes long.")
    
    with open(file_name, 'r+b') as f:
        f.seek(page_number * PAGE_SIZE)
        f.write(page_data)



def Calculate_free_space(page_data):
    free_space_offset = struct.unpack('>H', page_data[4094:4096])[0]
    slot_count = struct.unpack('>H', page_data[4092:4094])[0]
    slot_table_start = 4092 - (slot_count * 4)
    free_space = slot_table_start - free_space_offset
    return max(0, free_space)



def insert_record_data_to_page_data(page_data, record_data):
    record_len = len(record_data)
    required_space = record_len + 4
    
    if Calculate_free_space(page_data) < required_space:
        raise ValueError("Not enough free space in this page to insert the record.")
    
    free_space_offset = struct.unpack('>H', page_data[4094:4096])[0]
    slot_count = struct.unpack('>H', page_data[4092:4094])[0]
    
    page_buffer = bytearray(page_data)
    
    format_record = f'{record_len}B'
    struct.pack_into(format_record, page_buffer, free_space_offset, *record_data)
    
    new_slot_pos = 4092 - (slot_count + 1) * 4
    struct.pack_into('>HH', page_buffer, new_slot_pos, free_space_offset, record_len)
    
    new_free_space_offset = free_space_offset + record_len
    new_slot_count = slot_count + 1
    
    struct.pack_into('>H', page_buffer, 4094, new_free_space_offset)
    struct.pack_into('>H', page_buffer, 4092, new_slot_count)
    
    return bytes(page_buffer)


def insert_record_to_file(file_name, record_data):
    record_len = len(record_data)
    required_space = record_len + 4
    
    if not os.path.exists(file_name) or os.path.getsize(file_name) == 0:
        create_heap_file(file_name)
        file_size = 0
    else:
        file_size = os.path.getsize(file_name)
    
    page_number = -1
    page_data = None
    
    if file_size > 0:
        last_page_number = (file_size // PAGE_SIZE) - 1
        last_page_data = read_page(file_name, last_page_number)
        if Calculate_free_space(last_page_data) >= required_space:
            page_number = last_page_number
            page_data = last_page_data
            
    if page_data is None:
        page_data = b'\x00' * PAGE_SIZE
        page_buffer = bytearray(page_data)
        struct.pack_into('>H', page_buffer, 4094, 0)
        struct.pack_into('>H', page_buffer, 4092, 0)
        page_data = bytes(page_buffer)
        
        page_data = insert_record_data_to_page_data(page_data, record_data)
        append_page(file_name, page_data)
        page_number = (os.path.getsize(file_name) // PAGE_SIZE) - 1
    else:
        page_data = insert_record_data_to_page_data(page_data, record_data)
        write_page(file_name, page_number, page_data)
        
    return page_number



def get_record_from_page(page_data, record_id):
    slot_count = struct.unpack('>H', page_data[4092:4094])[0]
    
    if record_id < 0 or record_id >= slot_count:
        raise ValueError(f"Record ID {record_id} is out of bounds (Total slots: {slot_count}).")
    
    slot_pos = 4092 - (record_id + 1) * 4
    record_offset, record_len = struct.unpack('>HH', page_data[slot_pos:slot_pos+4])
    
    return page_data[record_offset:record_offset + record_len]


def get_record_from_file(file_name, page_number, record_id):
    page_data = read_page(file_name, page_number)
    return get_record_from_page(page_data, record_id)



def get_all_record_from_page(page_data):
    slot_count = struct.unpack('>H', page_data[4092:4094])[0]
    records = []
    
    for record_id in range(slot_count):
        record = get_record_from_page(page_data, record_id)
        records.append(record)
        
    return records


def get_all_record_from_file(file_name):
    if not os.path.exists(file_name) or os.path.getsize(file_name) == 0:
        return []
        
    file_size = os.path.getsize(file_name)
    num_pages = file_size // PAGE_SIZE
    all_records = []
    
    for page_num in range(num_pages):
        page_data = read_page(file_name, page_num)
        page_records = get_all_record_from_page(page_data)
        for rec_id, rec in enumerate(page_records):
            all_records.append({
                'page_number': page_num,
                'record_id': rec_id,
                'record_data': rec
            })
            
    return all_records

if __name__ == "__main__":
    db_file = "test_large_heap.bin"
    
    create_heap_file(db_file)
    
    records = [
        b"Database_Management_Systems",
        b"Slotted_Page_Architecture",
        b"Variable_Length_Records",
        b"Heap_File_Organization",
        b"Byte_Level_Manipulation",
        b"Python_Struct_Module",
        b"Binary_File_Operations",
        b"Free_Space_Management",
        b"Page_Footer_Metadata",
        b"Slot_Table_Entries",
        b"Artificial_Intelligence",
        b"Machine_Learning_Lab",
        b"Data_Structures_2026",
        b"Advanced_Algorithms",
        b"Information_Security"
    ]
    
    for i, rec in enumerate(records):
        page_num = insert_record_to_file(db_file, rec)
        print(f"Inserted Record {i} -> Page {page_num}")
        
    print("\n--- Free Space Check ---")
    for p in range(os.path.getsize(db_file) // PAGE_SIZE):
        page_data = read_page(db_file, p)
        free = Calculate_free_space(page_data)
        print(f"Page {p} Free Space: {free} bytes")
        
    print("\n--- All Stored Records ---")
    all_recs = get_all_record_from_file(db_file)
    for rec in all_recs:
        print(f"Page: {rec['page_number']} | Record ID: {rec['record_id']} | Data: {rec['record_data']}")