import os
import struct
import re
from heap_file import insert_record_to_file, get_all_record_from_file


def get_table_schema(schema, table_name):
    for table in schema:
        if table["table_name"] == table_name:
            return table
    raise ValueError(f"Table '{table_name}' not found in schema.")


def encode_record(record_dict, table_name, schema) -> bytes:
    table_def = get_table_schema(schema, table_name)
    encoded_bytes = bytearray()
    
    for field in table_def["fields"]:
        fname = field["name"]
        ftype = field["type"]
        val = record_dict.get(fname)
        
        if ftype == "int":
            encoded_bytes.extend(struct.pack('>i', int(val) if val is not None else 0))
        elif ftype == "float":
            encoded_bytes.extend(struct.pack('>f', float(val) if val is not None else 0.0))
        elif ftype.startswith("char("):
            n = int(re.search(r'\d+', ftype).group())
            val_str = str(val) if val is not None else ""
            val_bytes = val_str.encode('utf-8')[:n]
            val_bytes = val_bytes.ljust(n, b'\x00')
            encoded_bytes.extend(val_bytes)
        elif ftype.startswith("varchar("):
            n = int(re.search(r'\d+', ftype).group())
            val_str = str(val) if val is not None else ""
            val_bytes = val_str.encode('utf-8')[:n]
            length_byte = len(val_bytes)
            encoded_bytes.append(length_byte)
            encoded_bytes.extend(val_bytes)
            
    return bytes(encoded_bytes)


def decode_record(record_bytes, table_name, schema) -> dict:
    table_def = get_table_schema(schema, table_name)
    record_dict = {}
    offset = 0
    
    for field in table_def["fields"]:
        fname = field["name"]
        ftype = field["type"]
        
        if ftype == "int":
            val = struct.unpack('>i', record_bytes[offset:offset+4])[0]
            record_dict[fname] = val
            offset += 4
        elif ftype == "float":
            val = struct.unpack('>f', record_bytes[offset:offset+4])[0]
            record_dict[fname] = val
            offset += 4
        elif ftype.startswith("char("):
            n = int(re.search(r'\d+', ftype).group())
            val_bytes = record_bytes[offset:offset+n]
            val_str = val_bytes.rstrip(b'\x00').decode('utf-8', errors='ignore')
            record_dict[fname] = val_str
            offset += n
        elif ftype.startswith("varchar("):
            n = int(re.search(r'\d+', ftype).group())
            length_byte = record_bytes[offset]
            offset += 1
            val_bytes = record_bytes[offset:offset+length_byte]
            val_str = val_bytes.decode('utf-8', errors='ignore')
            record_dict[fname] = val_str
            offset += n
            
    return record_dict


def insert_structured_record(table_name, schema, record_dict):
    table_def = get_table_schema(schema, table_name)
    file_name = table_def["file_name"]
    encoded = encode_record(record_dict, table_name, schema)
    return insert_record_to_file(file_name, encoded)


def read_all_structured_records(table_name, schema):
    table_def = get_table_schema(schema, table_name)
    file_name = table_def["file_name"]
    raw_records = get_all_record_from_file(file_name)
    
    decoded_records = []
    for r in raw_records:
        decoded = decode_record(r["record_data"], table_name, schema)
        decoded_records.append({
            'page_number': r['page_number'],
            'record_id': r['record_id'],
            'record': decoded
        })
    return decoded_records


def parse_select_query(query, schema) -> dict:
    query_clean = query.strip().rstrip(';')
    where_match = re.search(r'\s+WHERE\s+(.+)', query_clean, re.IGNORECASE)
    conditions = []
    
    if where_match:
        cond_str = where_match.group(1).strip()
        query_clean = query_clean[:where_match.start()].strip()
        
        # دعم شروط متعددة مفصولة بـ AND (الجزء الاختياري)
        sub_conds = re.split(r'\s+AND\s+', cond_str, flags=re.IGNORECASE)
        for sc in sub_conds:
            # البحث عن معاملات المقارنة (>=, <=, !=, >, <, =)
            match_op = re.search(r'(>=|<=|!=|>|<|=)', sc)
            if match_op:
                op = match_op.group(1)
                parts = sc.split(op)
                field_name = parts[0].strip()
                val_raw = parts[1].strip()
                
                if val_raw.startswith("'") and val_raw.endswith("'"):
                    val = val_raw[1:-1]
                elif val_raw.startswith('"') and val_raw.endswith('"'):
                    val = val_raw[1:-1]
                else:
                    try:
                        val = float(val_raw) if '.' in val_raw else int(val_raw)
                    except ValueError:
                        val = val_raw
                conditions.append({"field": field_name, "op": op, "value": val})

    match = re.match(r'SELECT\s+(.*?)\s+FROM\s+(\w+)', query_clean, re.IGNORECASE)
    if not match:
        raise ValueError(f"Invalid SELECT query format: {query}")
    
    fields_part = match.group(1).strip()
    table_name = match.group(2).strip()
    fields = '*' if fields_part == '*' else [f.strip() for f in fields_part.split(',')]
    
    return {
        "fields": fields,
        "table": table_name,
        "conditions": conditions  # يدعم شرطاً مفرداً أو شروط متعددة بـ AND
    }


def parse_insert_query(query, schema) -> dict:
    query_clean = query.strip().rstrip(';')
    match = re.match(r'INSERT\s+INTO\s+(\w+)\s*\((.*?)\)\s*VALUES\s*\((.*?)\)', query_clean, re.IGNORECASE)
    if not match:
        raise ValueError(f"Invalid INSERT query format: {query}")
        
    table_name = match.group(1).strip()
    fields = [f.strip() for f in match.group(2).split(',')]
    vals_raw = [v.strip() for v in match.group(3).split(',')]
    values = []
    for v in vals_raw:
        if v.startswith("'") and v.endswith("'"):
            values.append(v[1:-1])
        elif v.startswith('"') and v.endswith('"'):
            values.append(v[1:-1])
        else:
            try:
                values.append(float(v) if '.' in v else int(v))
            except ValueError:
                values.append(v)
                
    return {
        "table": table_name,
        "fields": fields,
        "values": values
    }


def execute_query(query, schema):
    query_upper = query.strip().upper()
    if query_upper.startswith("SELECT"):
        parsed = parse_select_query(query, schema)
        table_name = parsed["table"]
        fields = parsed["fields"]
        conditions = parsed["conditions"]
        
        all_recs = read_all_structured_records(table_name, schema)
        result = []
        
        for item in all_recs:
            rec = item["record"]
            match_all = True
            
            # تقييم جميع الشروط (مع دعم معاملات المقارنة الاختيارية)
            for cond in conditions:
                c_field = cond["field"]
                op = cond["op"]
                c_val = cond["value"]
                
                if c_field not in rec:
                    match_all = False
                    break
                
                r_val = rec[c_field]
                
                if op == '=' and not (r_val == c_val):
                    match_all = False
                    break
                elif op == '!=' and not (r_val != c_val):
                    match_all = False
                    break
                elif op == '>' and not (r_val > c_val):
                    match_all = False
                    break
                elif op == '<' and not (r_val < c_val):
                    match_all = False
                    break
                elif op == '>=' and not (r_val >= c_val):
                    match_all = False
                    break
                elif op == '<=' and not (r_val <= c_val):
                    match_all = False
                    break
            
            if match_all:
                if fields == '*':
                    result.append(rec)
                else:
                    proj = {f: rec[f] for f in fields if f in rec}
                    result.append(proj)
        return result

    elif query_upper.startswith("INSERT"):
        parsed = parse_insert_query(query, schema)
        table_name = parsed["table"]
        fields = parsed["fields"]
        values = parsed["values"]
        
        record_dict = dict(zip(fields, values))
        page_num = insert_structured_record(table_name, schema, record_dict)
        return {"status": "success", "page_number": page_num, "inserted_record": record_dict}
    else:
        raise ValueError("Unsupported query type.")


if __name__ == "__main__":
    schema = [
        {
            "table_name": "Employee",
            "file_name": "employee_heap.bin",
            "fields": [
                {"name": "id", "type": "int"},
                {"name": "name", "type": "char(20)"},
                {"name": "salary", "type": "float"}
            ]
        }
    ]
    
    if os.path.exists("employee_heap.bin"):
        os.remove("employee_heap.bin")
        
    q1 = "INSERT INTO Employee (id, name, salary) VALUES (1, 'fares', 4500.5);"
    q2 = "INSERT INTO Employee (id, name, salary) VALUES (2, 'ali', 5200.0);"
    q3 = "INSERT INTO Employee (id, name, salary) VALUES (3, 'yassin', 3900.25);"
    
    execute_query(q1, schema)
    execute_query(q2, schema)
    execute_query(q3, schema)
    
    print("SELECT * FROM Employee:")
    print(execute_query("SELECT * FROM Employee;", schema))
    
    print("\nSELECT name, salary FROM Employee WHERE id >= 2 AND salary < 6000:")
    print(execute_query("SELECT name, salary FROM Employee WHERE id >= 2 AND salary < 6000;", schema))
