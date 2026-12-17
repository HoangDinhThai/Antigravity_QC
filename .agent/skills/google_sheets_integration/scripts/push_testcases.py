# -*- coding: utf-8 -*-
import os
import sys
import re
import argparse
import io

if sys.platform.startswith('win'):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

try:
    from google.oauth2 import service_account
    from googleapiclient.discovery import build
except ImportError:
    print("Vui lòng cài đặt thư viện cần thiết: pip install google-api-python-client google-auth", file=sys.stderr)
    sys.exit(1)

def clean_markdown(text):
    if not text:
        return ""
    s = text
    s = re.sub(r'<br\s*/?>', '\n', s, flags=re.IGNORECASE)
    s = re.sub(r'\s*->\s*', '\n', s)
    s = s.replace('**', '').replace('*', '').replace('`', '')
    # Bóc nháy đơn bọc quanh giá trị (vd: : 'abc' -> : abc)
    s = re.sub(r':\s*[\'"]([^\'"]+)[\'"]', r': \1', s)
    return s.strip()

def format_spaced_text(text):
    if not text:
        return ""
    s = text
    s = re.sub(r'<br\s*/?>', '\n', s, flags=re.IGNORECASE)
    s = re.sub(r'\s*->\s*', '\n', s)
    s = s.replace('**', '').replace('*', '').replace('`', '')
    lines = [l.strip() for l in s.splitlines() if l.strip()]
    if len(lines) <= 1:
        return s.strip()
    return "\n\n".join(lines)

def clean_module_name(name):
    if not name:
        return ""
    cleaned = re.sub(r'^[\s\d\.\-_:]+\s*', '', name).strip()
    return cleaned if cleaned else name.strip()

def normalize_priority(raw):
    if not raw:
        return 'Normal'
    clean = raw.strip().lower()
    if clean in ('critical', 'high'):
        return 'High'
    if clean in ('medium', 'normal'):
        return 'Normal'
    if clean == 'low':
        return 'Low'
    return raw.strip()

def parse_sheet_url(url):
    id_match = re.search(r'/d/([a-zA-Z0-9-_]+)', url)
    if not id_match:
        raise ValueError(f"Không tìm thấy Spreadsheet ID trong URL: {url}")
    spreadsheet_id = id_match.group(1)
    gid_match = re.search(r'gid=([0-9]+)', url)
    gid = gid_match.group(1) if gid_match else "0"
    return spreadsheet_id, gid

def parse_markdown_testcases(md_content):
    lines = md_content.splitlines()
    table_lines = [l.strip() for l in lines if l.strip().startswith('|') and l.strip().endswith('|')]
    if not table_lines:
        raise ValueError("Không tìm thấy bảng Markdown nào trong nội dung.")

    raw_rows = []
    for line in table_lines:
        cells = [c.strip() for c in line.split('|')[1:-1]]
        raw_rows.append(cells)

    valid_rows = [r for r in raw_rows if not all(re.match(r'^[-:\s]+$', c) for c in r)]
    if len(valid_rows) < 2:
        raise ValueError("Bảng Markdown phải có ít nhất 1 dòng tiêu đề và 1 dòng dữ liệu.")

    header = [h.lower() for h in valid_rows[0]]

    def find_col(keywords, exclude_index=-1):
        for kw in keywords:
            for idx, h in enumerate(header):
                if idx != exclude_index and kw in h:
                    return idx
        return -1

    col_tc_id = find_col(['tc id', 'mã tc', 'id'])
    col_feature = find_col(['feature', 'chức năng lớn', 'khối tính năng', 'phân hệ', 'module'])
    if col_feature != -1:
        col_title1 = find_col(['test case title_1', 'title 1', 'tiêu đề 1', 'test scenario', 'kịch bản', 'chủ đề'], col_feature)
        col_title2 = find_col(['test case title_2', 'title 2', 'tiêu đề 2', 'test case', 'chi tiết', 'tiêu đề', 'mô tả'], col_title1)
    else:
        col_title1 = find_col(['title 1', 'feature', 'chức năng', 'tính năng', 'phân hệ', 'module'])
        col_title2 = find_col(['title 2', 'test scenario', 'kịch bản', 'tiêu đề', 'mô tả', 'title'], col_title1)

    col_pre = find_col(['pre-condition', 'precondition', 'tiền điều kiện', 'điều kiện'])
    col_steps = find_col(['test steps', 'bước thực hiện', 'các bước', 'steps', 'step'])
    col_data = find_col(['test data', 'dữ liệu test', 'dữ liệu', 'data'])
    col_exp = find_col(['expected result', 'kết quả mong đợi', 'kết quả', 'expected'])
    col_priority = find_col(['priority', 'độ ưu tiên', 'mức độ ưu tiên'])

    test_cases = []
    current_feature = ""
    current_title1 = ""
    for r in valid_rows[1:]:
        if len(r) < 5 or (r[0] and 'tc id' in r[0].lower()):
            continue
        tc_id = clean_markdown(r[col_tc_id]) if col_tc_id != -1 and col_tc_id < len(r) else ""
        
        raw_feature = ""
        raw_title1 = ""
        raw_title2 = ""

        if col_feature != -1:
            raw_feature = clean_markdown(r[col_feature]) if col_feature < len(r) else ""
            raw_title1 = clean_markdown(r[col_title1]) if col_title1 != -1 and col_title1 < len(r) else ""
            raw_title2 = clean_markdown(r[col_title2]) if col_title2 != -1 and col_title2 < len(r) else ""
        else:
            raw_feature = clean_markdown(r[col_title1]) if col_title1 != -1 and col_title1 < len(r) else ""
            old_t2 = clean_markdown(r[col_title2]) if col_title2 != -1 and col_title2 < len(r) else ""
            if " - " in old_t2:
                parts = old_t2.split(" - ")
                raw_title1 = parts[0].strip()
                raw_title2 = " - ".join(parts[1:]).strip()
            else:
                raw_title1 = old_t2
                raw_title2 = ""

        if raw_feature:
            current_feature = raw_feature
            current_title1 = raw_title1 or ""
        else:
            raw_feature = current_feature
            if raw_title1:
                current_title1 = raw_title1
            else:
                raw_title1 = current_title1

        if raw_title2 and (raw_title2 in ['""', "''"] or (raw_title1 and raw_title2.strip().lower() == raw_title1.strip().lower())):
            raw_title2 = ""

        pre = clean_markdown(r[col_pre]) if col_pre != -1 and col_pre < len(r) else ""
        steps = format_spaced_text(r[col_steps]) if col_steps != -1 and col_steps < len(r) else ""
        data = clean_markdown(r[col_data]) if col_data != -1 and col_data < len(r) else ""
        exp = format_spaced_text(r[col_exp]) if col_exp != -1 and col_exp < len(r) else ""
        raw_pri = clean_markdown(r[col_priority]) if col_priority != -1 and col_priority < len(r) else "Normal"
        priority = normalize_priority(raw_pri)

        if not raw_feature and not raw_title1 and not raw_title2 and not steps and not exp:
            continue

        test_cases.append({
            "tc_id": tc_id,
            "feature": raw_feature,
            "title1": raw_title1,
            "title2": raw_title2,
            "pre": pre,
            "steps": steps,
            "data": data,
            "exp": exp,
            "priority": priority
        })

    return test_cases

def main():
    parser = argparse.ArgumentParser(description="Đẩy test cases lên Google Sheets VNTEST chuẩn 15 cột.")
    parser.add_argument("--url", required=True, help="URL Google Sheets")
    parser.add_argument("--file", help="Đường dẫn file markdown")
    parser.add_argument("--content", help="Chuỗi markdown")
    parser.add_argument("--module", default="", help="Tên Module lớn")
    parser.add_argument("--tester", default="ThaiHD", help="Mã Tester")

    args = parser.parse_args()

    if not args.file and not args.content:
        print("Lỗi: Phải cung cấp --file hoặc --content", file=sys.stderr)
        sys.exit(1)

    if args.file:
        with open(args.file, "r", encoding="utf-8") as f:
            md_content = f.read()
    else:
        md_content = args.content

    test_cases = parse_markdown_testcases(md_content)
    print(f"Đã trích xuất thành công {len(test_cases)} kịch bản kiểm thử từ Markdown.")

    spreadsheet_id, gid = parse_sheet_url(args.url)
    print(f"Spreadsheet ID: {spreadsheet_id}, GID: {gid}")

    script_dir = os.path.dirname(os.path.abspath(__file__))
    creds_path = os.path.join(script_dir, "..", "credentials", "service_account.json")
    if not os.path.exists(creds_path):
        print(f"Lỗi: Không tìm thấy file credentials tại {creds_path}", file=sys.stderr)
        sys.exit(1)

    scopes = ['https://www.googleapis.com/auth/spreadsheets']
    creds = service_account.Credentials.from_service_account_file(creds_path, scopes=scopes)
    service = build('sheets', 'v4', credentials=creds)

    meta = service.spreadsheets().get(spreadsheetId=spreadsheet_id).execute()
    sheet_list = meta.get('sheets', [])

    target_sheet = None
    for s in sheet_list:
        props = s.get('properties', {})
        if str(props.get('sheetId')) == gid:
            target_sheet = s
            break

    if not target_sheet:
        target_sheet = sheet_list[0]

    target_title = target_sheet['properties']['title']
    target_id = target_sheet['properties']['sheetId']
    print(f"Tab mục tiêu ban đầu: '{target_title}' (Sheet ID: {target_id})")

    # Tự động suy ra tên module nếu chưa được truyền qua --module
    if not args.module:
        heading_match = re.search(r'^#\s+(?:Test Cases?\s*[-:]*\s*)?(.*)$', md_content, flags=re.MULTILINE)
        if heading_match and heading_match.group(1).strip():
            args.module = heading_match.group(1).strip()
        elif test_cases and test_cases[0].get('feature'):
            args.module = test_cases[0]['feature']

    # Đổi tên tab sheet thành tên module nếu có module và tên khác hiện tại
    if args.module and target_title != args.module:
        print(f"Đang đổi tên tab từ '{target_title}' thành '{args.module}'...")
        try:
            service.spreadsheets().batchUpdate(
                spreadsheetId=spreadsheet_id,
                body={'requests': [{
                    'updateSheetProperties': {
                        'properties': {
                            'sheetId': target_id,
                            'title': args.module
                         },
                        'fields': 'title'
                    }
                }]}
            ).execute()
            print(f"Đã đổi tên tab thành công sang: '{args.module}'!")
            target_title = args.module
        except Exception as e:
            print(f"Cảnh báo: Không thể đổi tên tab thành '{args.module}': {e}", file=sys.stderr)

    # Cập nhật Header Metadata (C1:C6)
    try:
        from datetime import date
        today_str = date.today().isoformat()
        hdr_module = clean_module_name(args.module or target_title)
        hdr_tester = args.tester or 'ThaiHD'
        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f"'{target_title}'!C1:C6",
            valueInputOption='USER_ENTERED',
            body={'values': [
                ['VNTEST'],
                [hdr_module],
                [hdr_tester],
                [today_str],
                [today_str],
                ['']
            ]}
        ).execute()
        print(f"Đã cập nhật Header Metadata (Module: '{hdr_module}', Creator: '{hdr_tester}', Ngày: '{today_str}').")
    except Exception as e:
        print(f"Cảnh báo: Không thể cập nhật Header Metadata: {e}", file=sys.stderr)

    # Unmerge nếu có
    merges = target_sheet.get('merges', [])
    data_merges = [m for m in merges if m.get('startRowIndex', 0) >= 10]
    if data_merges:
        print(f"Đang unmerge {len(data_merges)} dải ô trong vùng dữ liệu...")
        unmerge_reqs = [{'unmergeCells': {'range': {
            'sheetId': target_id,
            'startRowIndex': m['startRowIndex'],
            'endRowIndex': m['endRowIndex'],
            'startColumnIndex': m['startColumnIndex'],
            'endColumnIndex': m['endColumnIndex']
        }}} for m in data_merges]
        service.spreadsheets().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={'requests': unmerge_reqs}
        ).execute()

    start_row = 12
    res_exist = service.spreadsheets().values().get(
        spreadsheetId=spreadsheet_id,
        range=f"'{target_title}'!A12:A2000"
    ).execute()
    exist_rows = res_exist.get('values', [])
    next_stt = 1
    if exist_rows:
        last_filled = -1
        for idx in range(len(exist_rows)-1, -1, -1):
            if exist_rows[idx] and exist_rows[idx][0].strip():
                last_filled = idx
                try:
                    next_stt = int(exist_rows[idx][0].strip()) + 1
                except ValueError:
                    pass
                break
        if last_filled != -1:
            start_row = 12 + last_filled + 1
            print(f"Ghi tiếp từ dòng {start_row}, STT bắt đầu từ {next_stt}.")

    sheet_rows = []
    for idx, tc in enumerate(test_cases):
        is_first = (idx == 0)
        is_new_feature = (idx == 0 or tc['feature'] != test_cases[idx - 1]['feature'])
        col_feature = tc['feature'] if is_new_feature else ""

        # Col B: Module (chỉ điền ở dòng đầu tiên, các dòng sau để trống ""; CẤM chứa số thứ tự)
        raw_module = args.module or target_title
        col_module = clean_module_name(raw_module) if is_first else ""

        # Col D: Test Case Title_1 (chỉ điền ở dòng đầu của nhóm Title_1 trong cùng Feature, các dòng sau để trống "" để gộp ô sạch sẽ)
        is_new_title1 = is_new_feature or (tc['title1'] != test_cases[idx - 1]['title1'])
        col_title1 = tc['title1'] if is_new_title1 else ""

        # Col E: Test Case Title_2 (kịch bản chi tiết, không lặp lại tiền tố của Title_1; nếu không có hoặc ca đơn lẻ trùng title1 thì để trống hoàn toàn)
        col_title2 = tc.get('title2') or (tc.get('title') if not tc.get('title1') else "")
        if col_title2 and (col_title2 in ['""', "''"] or (tc.get('title1') and col_title2.strip().lower() == tc.get('title1').strip().lower())):
            col_title2 = ""

        # Col F: Pre-Condition (chỉ điền ở dòng đầu của nhóm trùng Pre-condition trong cùng Title_1 & Feature, các dòng sau để trống "" để gộp ô sạch sẽ)
        curr_pre = (tc.get('pre') or '').strip()
        prev_pre = (test_cases[idx - 1].get('pre') or '').strip() if idx > 0 else ''
        is_new_pre = is_new_title1 or not curr_pre or (curr_pre != prev_pre)
        col_pre = tc['pre'] if is_new_pre else ""

        row = [
            str(next_stt + idx),
            col_module,
            col_feature,
            col_title1,
            col_title2,
            col_pre,
            tc['steps'],
            tc['data'],
            tc['exp'],
            tc['priority'],
            "UnTest",
            "",
            args.tester if is_first else "",
            "",
            tc['tc_id']
        ]
        sheet_rows.append(row)

    batch_size = 40
    curr_row = start_row
    total_updated = 0
    for b in range(0, len(sheet_rows), batch_size):
        batch = sheet_rows[b:b+batch_size]
        end_r = curr_row + len(batch) - 1
        rng = f"'{target_title}'!A{curr_row}:O{end_r}"
        res = service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=rng,
            valueInputOption='USER_ENTERED',
            body={'values': batch}
        ).execute()
        total_updated += res.get('updatedRows', len(batch))
        print(f"  -> Đã cập nhật xong: {rng} ({len(batch)} dòng)")
        curr_row = end_r + 1

    # Tự động gộp ô (Merge) cột Feature (C) và Test Case Title_1 (D) & Định dạng chuẩn
    # 1. Gom nhóm Feature (Cột C)
    feature_blocks = []
    current_block = None
    for idx, tc in enumerate(test_cases):
        f_name = tc.get('feature', '')
        curr_r = start_row + idx
        if not current_block or current_block['name'] != f_name:
            if current_block and current_block['name']:
                feature_blocks.append(current_block)
            current_block = {'name': f_name, 'start_row': curr_r, 'end_row': curr_r}
        else:
            current_block['end_row'] = curr_r
    if current_block and current_block['name']:
        feature_blocks.append(current_block)

    # 2. Gom nhóm Test Case Title_1 (Cột D) trong từng nhóm Feature
    title1_blocks = []
    current_t1_block = None
    for idx, tc in enumerate(test_cases):
        f_name = tc.get('feature', '')
        t1_name = tc.get('title1', '')
        curr_r = start_row + idx
        group_key = f"{f_name}:::{t1_name}"
        if not current_t1_block or current_t1_block['key'] != group_key:
            if current_t1_block and current_t1_block['name']:
                title1_blocks.append(current_t1_block)
            current_t1_block = {'key': group_key, 'name': t1_name, 'start_row': curr_r, 'end_row': curr_r}
        else:
            current_t1_block['end_row'] = curr_r
    if current_t1_block and current_t1_block['name']:
        title1_blocks.append(current_t1_block)

    # 3. Gom nhóm Pre-Condition (Cột F) trong từng nhóm Title_1 & Feature khi trùng Pre-condition
    pre_blocks = []
    current_pre_block = None
    for idx, tc in enumerate(test_cases):
        f_name = tc.get('feature', '')
        t1_name = tc.get('title1', '')
        pre_val = (tc.get('pre') or '').strip()
        curr_r = start_row + idx
        group_key = f"{f_name}:::{t1_name}:::{pre_val}"
        if not current_pre_block or current_pre_block['key'] != group_key:
            if current_pre_block and current_pre_block['name']:
                pre_blocks.append(current_pre_block)
            current_pre_block = {'key': group_key, 'name': pre_val, 'start_row': curr_r, 'end_row': curr_r}
        else:
            current_pre_block['end_row'] = curr_r
    if current_pre_block and current_pre_block['name']:
        pre_blocks.append(current_pre_block)

    merge_requests = []

    # Merge Cột Feature (Cột C: 2 to 3)
    for b in feature_blocks:
        if b['end_row'] > b['start_row']:
            merge_requests.append({
                'mergeCells': {
                    'range': {
                        'sheetId': target_id,
                        'startRowIndex': b['start_row'] - 1,
                        'endRowIndex': b['end_row'],
                        'startColumnIndex': 2,
                        'endColumnIndex': 3
                    },
                    'mergeType': 'MERGE_ALL'
                }
            })

    # Merge Cột Test Case Title_1 (Cột D: 3 to 4)
    for b in title1_blocks:
        if b['end_row'] > b['start_row']:
            merge_requests.append({
                'mergeCells': {
                    'range': {
                        'sheetId': target_id,
                        'startRowIndex': b['start_row'] - 1,
                        'endRowIndex': b['end_row'],
                        'startColumnIndex': 3,
                        'endColumnIndex': 4
                    },
                    'mergeType': 'MERGE_ALL'
                }
            })

    # Merge Cột Pre-Condition (Cột F: 5 to 6) khi trùng Pre-condition
    for b in pre_blocks:
        if b['end_row'] > b['start_row'] and b['name']:
            merge_requests.append({
                'mergeCells': {
                    'range': {
                        'sheetId': target_id,
                        'startRowIndex': b['start_row'] - 1,
                        'endRowIndex': b['end_row'],
                        'startColumnIndex': 5,
                        'endColumnIndex': 6
                    },
                    'mergeType': 'MERGE_ALL'
                }
            })

    end_data_row = start_row + len(test_cases)
    # Định dạng Cột C: Center, Middle, Bold
    merge_requests.append({
        'repeatCell': {
            'range': {
                'sheetId': target_id,
                'startRowIndex': start_row - 1,
                'endRowIndex': end_data_row - 1,
                'startColumnIndex': 2,
                'endColumnIndex': 3
            },
            'cell': {
                'userEnteredFormat': {
                    'horizontalAlignment': 'CENTER',
                    'verticalAlignment': 'MIDDLE',
                    'wrapStrategy': 'WRAP',
                    'textFormat': {
                        'fontFamily': 'Arial',
                        'fontSize': 10,
                        'bold': True
                    }
                }
            },
            'fields': 'userEnteredFormat(horizontalAlignment,verticalAlignment,wrapStrategy,textFormat)'
        }
    })

    # Định dạng Cột D: Left, Middle, Bold
    merge_requests.append({
        'repeatCell': {
            'range': {
                'sheetId': target_id,
                'startRowIndex': start_row - 1,
                'endRowIndex': end_data_row - 1,
                'startColumnIndex': 3,
                'endColumnIndex': 4
            },
            'cell': {
                'userEnteredFormat': {
                    'horizontalAlignment': 'LEFT',
                    'verticalAlignment': 'MIDDLE',
                    'wrapStrategy': 'WRAP',
                    'textFormat': {
                        'fontFamily': 'Arial',
                        'fontSize': 10,
                        'bold': True
                    }
                }
            },
            'fields': 'userEnteredFormat(horizontalAlignment,verticalAlignment,wrapStrategy,textFormat)'
        }
    })

    # Định dạng Cột F (Pre-Condition): Left, Middle, Arial 10pt
    merge_requests.append({
        'repeatCell': {
            'range': {
                'sheetId': target_id,
                'startRowIndex': start_row - 1,
                'endRowIndex': end_data_row - 1,
                'startColumnIndex': 5,
                'endColumnIndex': 6
            },
            'cell': {
                'userEnteredFormat': {
                    'horizontalAlignment': 'LEFT',
                    'verticalAlignment': 'MIDDLE',
                    'wrapStrategy': 'WRAP',
                    'textFormat': {
                        'fontFamily': 'Arial',
                        'fontSize': 10
                    }
                }
            },
            'fields': 'userEnteredFormat(horizontalAlignment,verticalAlignment,wrapStrategy,textFormat)'
        }
    })

    # Borders cho Cột C và D
    border_style = {
        'style': 'SOLID',
        'width': 1,
        'colorStyle': {'rgbColor': {'red': 0, 'green': 0, 'blue': 0}}
    }
    merge_requests.append({
        'updateBorders': {
            'range': {
                'sheetId': target_id,
                'startRowIndex': start_row - 1,
                'endRowIndex': end_data_row - 1,
                'startColumnIndex': 2,
                'endColumnIndex': 4
            },
            'top': border_style,
            'bottom': border_style,
            'left': border_style,
            'right': border_style,
            'innerHorizontal': border_style,
            'innerVertical': border_style
        }
    })

    # Gộp ô Cột Module (Cột B: 1 to 2) và Cột Tester (Cột M: 12 to 13)
    if len(sheet_rows) > 1:
        merge_requests.append({
            'mergeCells': {
                'range': {
                    'sheetId': target_id,
                    'startRowIndex': start_row - 1,
                    'endRowIndex': end_data_row - 1,
                    'startColumnIndex': 1,
                    'endColumnIndex': 2
                },
                'mergeType': 'MERGE_ALL'
            }
        })
        merge_requests.append({
            'mergeCells': {
                'range': {
                    'sheetId': target_id,
                    'startRowIndex': start_row - 1,
                    'endRowIndex': end_data_row - 1,
                    'startColumnIndex': 12,
                    'endColumnIndex': 13
                },
                'mergeType': 'MERGE_ALL'
            }
        })

    # Định dạng Cột B (Module): Center, Middle, Bold
    merge_requests.append({
        'repeatCell': {
            'range': {
                'sheetId': target_id,
                'startRowIndex': start_row - 1,
                'endRowIndex': end_data_row - 1,
                'startColumnIndex': 1,
                'endColumnIndex': 2
            },
            'cell': {
                'userEnteredFormat': {
                    'horizontalAlignment': 'CENTER',
                    'verticalAlignment': 'MIDDLE',
                    'wrapStrategy': 'WRAP',
                    'textFormat': {
                        'fontFamily': 'Arial',
                        'fontSize': 10,
                        'bold': True
                    }
                }
            },
            'fields': 'userEnteredFormat(horizontalAlignment,verticalAlignment,wrapStrategy,textFormat)'
        }
    })

    # Định dạng Cột M (Tester): Center, Middle, Bold
    merge_requests.append({
        'repeatCell': {
            'range': {
                'sheetId': target_id,
                'startRowIndex': start_row - 1,
                'endRowIndex': end_data_row - 1,
                'startColumnIndex': 12,
                'endColumnIndex': 13
            },
            'cell': {
                'userEnteredFormat': {
                    'horizontalAlignment': 'CENTER',
                    'verticalAlignment': 'MIDDLE',
                    'wrapStrategy': 'WRAP',
                    'textFormat': {
                        'fontFamily': 'Arial',
                        'fontSize': 10,
                        'bold': True
                    }
                }
            },
            'fields': 'userEnteredFormat(horizontalAlignment,verticalAlignment,wrapStrategy,textFormat)'
        }
    })

    # Sao chép Data Validation Dropdown Chip chuẩn từ sheet mẫu (13.1. Danh sách thiết bị)
    template_sheet = next((s for s in sheet_list if s.get('properties', {}).get('title') == '13.1. Danh sách thiết bị'), sheet_list[0])
    template_sheet_id = template_sheet['properties']['sheetId']

    merge_requests.append({
        'copyPaste': {
            'source': {
                'sheetId': template_sheet_id,
                'startRowIndex': 11,
                'endRowIndex': 12,
                'startColumnIndex': 9,
                'endColumnIndex': 11
            },
            'destination': {
                'sheetId': target_id,
                'startRowIndex': start_row - 1,
                'endRowIndex': end_data_row - 1,
                'startColumnIndex': 9,
                'endColumnIndex': 11
            },
            'pasteType': 'PASTE_DATA_VALIDATION'
        }
    })

    # Căn giữa cột Priority (J) và Web (K)
    merge_requests.append({
        'repeatCell': {
            'range': {
                'sheetId': target_id,
                'startRowIndex': start_row - 1,
                'endRowIndex': end_data_row - 1,
                'startColumnIndex': 9,
                'endColumnIndex': 11
            },
            'cell': {
                'userEnteredFormat': {
                    'horizontalAlignment': 'CENTER',
                    'verticalAlignment': 'MIDDLE'
                }
            },
            'fields': 'userEnteredFormat(horizontalAlignment,verticalAlignment)'
        }
    })

    if merge_requests:
        f_merge_count = len([b for b in feature_blocks if b['end_row'] > b['start_row']])
        t1_merge_count = len([b for b in title1_blocks if b['end_row'] > b['start_row']])
        pre_merge_count = len([b for b in pre_blocks if b['end_row'] > b['start_row'] and b['name']])
        print(f"Đang thực hiện gộp {f_merge_count} nhóm Feature, {t1_merge_count} nhóm Title_1, {pre_merge_count} nhóm Pre-Condition và định dạng chuẩn...")
        service.spreadsheets().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={'requests': merge_requests}
        ).execute()
        print("Đã gộp ô và định dạng thành công!")

    # Tự động cắt tỉa / xóa sạch toàn bộ hàng thừa (empty trailing rows) bên dưới bảng test cases
    final_data_row = end_data_row - 1

    # Cập nhật công thức thống kê tại Header (G1:K9)
    try:
        service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f"'{target_title}'!G1:K9",
            valueInputOption='USER_ENTERED',
            body={'values': [
                ["Priority", "=SUM(H2:H4)", "High", "Passed", f'=COUNTIFS(J12:J{final_data_row},"High",K12:K{final_data_row},"Passed")'],
                ["High", "=SUM(K1:K3)", "", "Failed", f'=COUNTIFS(J12:J{final_data_row},"High",K12:K{final_data_row},"Failed")'],
                ["Normal", "=SUM(K4:K6)", "", "UnTest", f'=COUNTIFS(J12:J{final_data_row},"High",K12:K{final_data_row},"UnTest")'],
                ["Low", "=SUM(K7:K9)", "Normal", "Passed", f'=COUNTIFS(J12:J{final_data_row},"Normal",K12:K{final_data_row},"Passed")'],
                ["", "", "", "Failed", f'=COUNTIFS(J12:J{final_data_row},"Normal",K12:K{final_data_row},"Failed")'],
                ["", "", "", "UnTest", f'=COUNTIFS(J12:J{final_data_row},"Normal",K12:K{final_data_row},"UnTest")'],
                ["", "", "Low", "Passed", f'=COUNTIFS(J12:J{final_data_row},"Low",K12:K{final_data_row},"Passed")'],
                ["", "", "", "Failed", f'=COUNTIFS(J12:J{final_data_row},"Low",K12:K{final_data_row},"Failed")'],
                ["", "", "", "UnTest", f'=COUNTIFS(J12:J{final_data_row},"Low",K12:K{final_data_row},"UnTest")']
            ]}
        ).execute()
        print(f"Đã cập nhật công thức thống kê Header G1:K9 tới dòng {final_data_row}.")
    except Exception as stat_err:
        print(f"Cảnh báo: Không thể cập nhật công thức thống kê Header: {stat_err}", file=sys.stderr)

    updated_meta = service.spreadsheets().get(
        spreadsheetId=spreadsheet_id,
        fields='sheets(properties(sheetId,gridProperties(rowCount)))'
    ).execute()
    live_sheet = next((s for s in updated_meta.get('sheets', []) if s.get('properties', {}).get('sheetId') == target_id), None)
    live_row_count = live_sheet.get('properties', {}).get('gridProperties', {}).get('rowCount', 0) if live_sheet else 0

    if live_row_count > final_data_row:
        print(f"Cắt tỉa hàng thừa: Sheet đang có {live_row_count} dòng, bảng kết thúc tại dòng {final_data_row}. Đang xóa {live_row_count - final_data_row} dòng thừa...")
        service.spreadsheets().batchUpdate(
            spreadsheetId=spreadsheet_id,
            body={'requests': [{
                'deleteDimension': {
                    'range': {
                        'sheetId': target_id,
                        'dimension': 'ROWS',
                        'startIndex': final_data_row,
                        'endIndex': live_row_count
                    }
                }
            }]}
        ).execute()
        print(f"Đã cắt gọn sheet vừa khít với {final_data_row} dòng dữ liệu.")

    print(f"\n🎉 Hoàn tất đẩy thành công {total_updated} test cases lên Google Sheet.")

if __name__ == '__main__':
    main()
