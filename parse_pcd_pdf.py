import glob
import json
import os
import re
from pypdf import PdfReader
from pypdf.generic import ContentStream


PDF_GLOB = r"C:\Users\LENOVO\Desktop\Kiệt (1)\PCD\*.pdf"
OUTPUT_JSON = r"C:\Users\LENOVO\Desktop\Kiệt (1)\PCD\questions_bank_phap_che_duoc.json"


def norm_text(s: str) -> str:
    if not s:
        return ""
    s = s.replace("\u01a3", "ư").replace("\u01a2", "Ư")
    s = re.sub(r"\s+", " ", s).strip()
    # Normalize broken legal document codes & spacing
    s = re.sub(r"TT-\s+BYT", "TT-BYT", s)
    s = re.sub(r"NĐ-\s+CP", "NĐ-CP", s)
    s = re.sub(r"/\s+NĐ-CP", "/NĐ-CP", s)
    s = re.sub(r"\s+([,?;:])", r"\1", s)
    s = s.replace("“ ", "“").replace(" ”", "”")
    # Fix repeated words & obvious typos from source PDF
    for bad, good in (
        ("đặc biệt đặc biệt", "đặc biệt"),
        ("quy định quy định", "quy định"),
        ("của của ", "của "),
        ("Dược là là ", "Dược là "),
        ("Chất đánh đáu", "Chất đánh dấu"),
        ("sãn xuất", "sản xuất"),
        ("mạo adnh", "mạo danh"),
        ("phỉa ghi", "phải ghi"),
        ("các chuwong", "các chương"),
        ("Nguyền tắc xấy dựng", "Nguyên tắc xây dựng"),
    ):
        s = s.replace(bad, good)
    s = re.sub(r"^ối với thuốc\b", "Đối với thuốc", s)
    return s


def norm_preserve_chars(s: str) -> str:
    if not s:
        return ""
    return s.replace("\u01a3", "ư").replace("\u01a2", "Ư")


def extract_page_elements(page, pno: int):
    """Extract visually-ordered rows (either paragraph headings or table cell rows) from a PDF page."""
    cs = ContentStream(page.get_contents(), page.pdf)
    stack = []
    cur_clip = None
    last_rect = None
    clips = []
    seen_clips = set()

    for operands, operator in cs.operations:
        op = operator.decode("latin1")
        if op == "q":
            stack.append(cur_clip)
        elif op == "Q":
            cur_clip = stack.pop() if stack else None
        elif op == "re" and len(operands) == 4:
            last_rect = tuple(float(v) for v in operands)
        elif op in ("W", "W*"):
            cur_clip = last_rect
        elif op in ("TJ", "Tj") and cur_clip:
            key = tuple(round(v, 2) for v in cur_clip)
            if key not in seen_clips and key[2] > 2 and key[3] > 2:
                seen_clips.add(key)
                clips.append(key)

    spans = []

    def visitor(text, cm, tm, fontDict, fontSize):
        if text:
            spans.append((tm[4], tm[5], norm_preserve_chars(text)))

    page.extract_text(visitor_text=visitor)

    # Also build layout lines for clean spacing of non-table headings
    layout_lines = [
        norm_text(l)
        for l in page.extract_text(extraction_mode="layout").splitlines()
        if l.strip()
    ]
    layout_no_space = {re.sub(r"\s+", "", l): l for l in layout_lines}

    cell_spans = {c: [] for c in clips}
    unassigned = []
    for x, y, t in spans:
        if not t.strip() and abs(x) < 1 and abs(y) < 1:
            continue
        cands = [
            c
            for c in clips
            if (c[0] - 0.25 <= x <= c[0] + c[2] + 0.25)
            and (c[1] - 1.2 <= y <= c[1] + c[3] + 1.2)
        ]
        if cands:
            best = min(cands, key=lambda c: c[2] * c[3])
            cell_spans[best].append((y, x, t))
        elif t.strip():
            unassigned.append((y, x, t))

    # Build clean cell objects: (cx, cy, cw, ch, text)
    cells = []
    for c in clips:
        sp = cell_spans[c]
        if not sp:
            continue
        sp.sort(key=lambda s: (-round(s[0], 1), s[1]))
        lines = []
        for y, x, t in sp:
            if not lines or abs(lines[-1][0] - y) > 2.5:
                lines.append([y, [(x, t)]])
            else:
                lines[-1][1].append((x, t))
        line_texts = []
        for _, segs in lines:
            segs.sort(key=lambda s: s[0])
            s = "".join(t for _, t in segs)
            s = re.sub(r"\s+", " ", s).strip()
            if s:
                line_texts.append(s)
        full_txt = re.sub(r"\s+", " ", " ".join(line_texts)).strip()
        if full_txt:
            cells.append((c[0], c[1], c[2], c[3], full_txt))

    # Group cells into rows by vertical interval overlap / y_top & y_bot matching
    # Note: cells in the same table row share the same (cy, ch) within ~1pt
    cells.sort(key=lambda item: (-round(item[1] + item[3], 1), item[0]))
    rows = []
    for cell in cells:
        cx, cy, cw, ch, txt = cell
        top = cy + ch
        placed = False
        for r in rows:
            if r["kind"] == "table_row":
                if abs(r["top"] - top) <= 2.0 and abs(r["bot"] - cy) <= 2.0:
                    r["cells"].append(cell)
                    placed = True
                    break
        if not placed:
            rows.append(
                {
                    "kind": "table_row",
                    "pno": pno,
                    "top": top,
                    "bot": cy,
                    "cells": [cell],
                }
            )
    for r in rows:
        r["cells"].sort(key=lambda c: c[0])

    # Group unassigned spans into heading lines
    unassigned.sort(key=lambda s: (-round(s[0], 1), s[1]))
    h_lines = []
    for y, x, t in unassigned:
        if not h_lines or abs(h_lines[-1][0] - y) > 3.5:
            h_lines.append([y, [(x, t)]])
        else:
            h_lines[-1][1].append((x, t))

    for y, segs in h_lines:
        segs.sort(key=lambda s: s[0])
        raw_join = re.sub(r"\s+", " ", "".join(t for _, t in segs)).strip()
        ns = re.sub(r"\s+", "", raw_join)
        clean_line = layout_no_space.get(ns, raw_join)
        # Fix fused "Câu5" if layout didn't separate
        clean_line = re.sub(r"^(Câu)(\d+)", r"\1 \2", clean_line)
        rows.append(
            {
                "kind": "heading",
                "pno": pno,
                "top": y + 10.0,
                "bot": y,
                "text": clean_line,
            }
        )

    rows.sort(key=lambda r: (-round(r["top"], 1), r.get("cells", [(0,)])[0][0]))
    return rows


def detect_table_columns(cells):
    """Given Header 2 cells (TT, Nội dung lựa chọn, Thuộc mục, TT, Tên mục, ...), return column X boundaries."""
    cols = {}
    tt_cells = [c for c in cells if c[4].strip() == "TT"]
    tt_cells.sort(key=lambda c: c[0])
    if len(tt_cells) >= 2:
        cols["tt_left"] = (tt_cells[0][0], tt_cells[0][0] + tt_cells[0][2])
        cols["tt_right"] = (tt_cells[1][0], tt_cells[1][0] + tt_cells[1][2])
    elif len(tt_cells) == 1:
        cols["tt_left"] = (tt_cells[0][0], tt_cells[0][0] + tt_cells[0][2])

    for cx, cy, cw, ch, txt in cells:
        low = txt.lower()
        if "nội dung" in low:
            cols["content"] = (cx, cx + cw)
        elif "thuộc" in low:
            cols["target"] = (cx, cx + cw)
        elif "tên" in low:
            cols["cat_name"] = (cx, cx + cw)
        elif "số lựa chọn" in low:
            cols["score_cnt"] = (cx, cx + cw)
        elif "điểm" in low:
            cols["score_pts"] = (cx, cx + cw)
    return cols


def assign_cell_to_col(cell, col_bounds):
    cx, cy, cw, ch, txt = cell
    mid = cx + cw / 2.0
    best_name = None
    best_dist = 1e9
    for name, (x0, x1) in col_bounds.items():
        if x0 - 2.0 <= mid <= x1 + 2.0:
            return name
        dist = min(abs(mid - x0), abs(mid - x1))
        if dist < best_dist:
            best_dist = dist
            best_name = name
    return best_name


def parse_chapter_num(text: str):
    m = re.match(r"^CHƯƠNG\s*(\d+)\b", text, re.I)
    if m:
        return int(m.group(1))
    return None


def main():
    pdfs = glob.glob(PDF_GLOB)
    if not pdfs:
        raise FileNotFoundError(f"No PDF found matching {PDF_GLOB}")
    pdf_path = pdfs[0]
    print("Parsing:", pdf_path)

    reader = PdfReader(pdf_path)
    all_rows = []
    for pno, page in enumerate(reader.pages, 1):
        all_rows.extend(extract_page_elements(page, pno))

    # Build raw logical stream handling chapters, sections, questions, embedded Page-17 block, and tables
    questions = []
    cur_chapter_id = 1
    cur_chapter_title = "LUẬT DƯỢC"
    cur_section = "Câu dễ"
    pending_q_num = None
    pending_q_page = 1

    active_q = None
    paused_q = None  # For Page 17 embedded Câu 1 inside Câu 2!
    active_col_bounds = None
    in_table = False

    def finalize_question(q):
        if not q:
            return
        # Clean prompt & determine questionType
        q["prompt"] = norm_text(q["prompt"])
        if q.get("table_rows"):
            # Build structured items & categories
            items = []
            cats_map = {}
            for row_dict in q["table_rows"]:
                cat_id_raw = row_dict.get("tt_right", "").strip()
                cat_name = norm_text(row_dict.get("cat_name", ""))
                if cat_id_raw.isdigit() and cat_name:
                    cats_map[int(cat_id_raw)] = cat_name

                tt_left = row_dict.get("tt_left", "").strip().lower()
                item_text = norm_text(row_dict.get("content", ""))
                target_raw = row_dict.get("target", "").strip()
                if tt_left and item_text:
                    items.append(
                        {
                            "key": tt_left,
                            "text": item_text,
                            "rawTarget": int(target_raw) if target_raw.isdigit() else None,
                        }
                    )

            categories = [{"id": k, "name": v} for k, v in sorted(cats_map.items())]
            # Determine subtype: true_false_group vs ordering vs matching
            cat_names_set = {c["name"].lower() for c in categories}
            is_tf = cat_names_set == {"đúng", "sai"}
            prompt_low = q["prompt"].lower()
            is_order = "sắp xếp" in prompt_low or "thứ tự" in prompt_low

            if is_tf:
                q["questionType"] = "true_false_group"
                q["typeLabel"] = "Đúng / Sai (Nhóm ý)"
            elif is_order:
                q["questionType"] = "ordering"
                q["typeLabel"] = "Sắp xếp thứ tự"
            else:
                q["questionType"] = "matching"
                q["typeLabel"] = "Ghép đôi"

            # Resolve target category for each item
            resolved_items = []
            pairs = []
            correct_answers = []
            for idx, it in enumerate(items):
                t_id = it["rawTarget"]
                if t_id == 0:
                    # iTest 1-to-1 row pairing convention: row i (1-indexed) pairs with TT = i
                    t_id = idx + 1
                cat_name = cats_map.get(t_id, "")
                if not cat_name:
                    q["needsReview"] = True
                    q["warningNote"] = (q.get("warningNote") or "") + f"Unmapped category id {t_id} for item {it['key']}. "
                resolved_items.append(
                    {
                        "key": it["key"],
                        "text": it["text"],
                        "categoryId": t_id,
                        "categoryName": cat_name,
                    }
                )
                pairs.append(
                    {
                        "key": it["key"],
                        "item": it["text"],
                        "matchId": t_id,
                        "match": cat_name,
                    }
                )
                correct_answers.append(f"{it['key']}) {it['text']} -> {cat_name}")

            q["options"] = [it["text"] for it in resolved_items]
            q["categories"] = categories
            q["items"] = resolved_items
            q["pairs"] = pairs
            q["correctAnswers"] = correct_answers
            q["correctIndices"] = []
        elif q.get("fill_answer") is not None:
            q["questionType"] = "fill_in_blank"
            q["typeLabel"] = "Điền khuyết"
            ans = q["fill_answer"].strip()
            q["options"] = []
            q["correctAnswers"] = [ans]
            q["correctIndices"] = []
        else:
            q["questionType"] = "single_choice"
            q["typeLabel"] = "Một đáp án"
            opts = [norm_text(o) for o in q.get("raw_options", []) if norm_text(o)]
            q["options"] = opts
            if opts:
                q["correctAnswers"] = [opts[0]]
                q["correctIndices"] = [0]
            else:
                q["correctAnswers"] = []
                q["correctIndices"] = []
                q["needsReview"] = True
                q["warningNote"] = "Missing options"

        # Cleanup internal fields
        q.pop("table_rows", None)
        q.pop("fill_answer", None)
        q.pop("raw_options", None)
        q.pop("last_field", None)
        q.pop("base_x", None)
        q.pop("last_row_pno", None)
        if q.get("warningNote"):
            q["warningNote"] = q["warningNote"].strip()
        else:
            q["warningNote"] = None
        questions.append(q)

    def start_new_question(q_num, pno, base_x=None):
        return {
            "id": 0,  # assigned at end
            "chapterId": cur_chapter_id,
            "chapter": f"Chương {cur_chapter_id}",
            "chapterTitle": cur_chapter_title,
            "section": cur_section if cur_chapter_id == 1 else None,
            "questionNumber": q_num,
            "questionType": "",
            "typeLabel": "",
            "difficulty": None,
            "level": None,
            "prompt": "",
            "options": [],
            "correctAnswers": [],
            "correctIndices": [],
            "sourcePage": pno,
            "needsReview": False,
            "warningNote": None,
            "raw_options": [],
            "table_rows": [],
            "fill_answer": None,
            "last_field": None,
            "base_x": base_x,
            "last_row_pno": pno,
        }

    idx = 0
    while idx < len(all_rows):
        row = all_rows[idx]
        pno = row["pno"]

        if row["kind"] == "heading":
            txt = row["text"]
            # Ignore document title
            if re.match(r"^\+?BỘ CÂU HỎI PHÁP CHẾ DƯỢC", txt, re.I):
                idx += 1
                continue

            # Check chapter heading
            ch_num = parse_chapter_num(txt)
            if ch_num is not None:
                if active_q:
                    finalize_question(active_q)
                    active_q = None
                in_table = False
                active_col_bounds = None
                pending_q_num = None

                cur_chapter_id = ch_num
                # Extract title after Chương X[:.\-–]
                title_part = re.sub(r"^CHƯƠNG\s*\d+\s*[:.\-–]?\s*", "", txt, flags=re.I).strip()
                # Check if next heading line(s) continue the uppercase chapter title!
                while idx + 1 < len(all_rows) and all_rows[idx + 1]["kind"] == "heading":
                    nxt = all_rows[idx + 1]["text"]
                    if (
                        not re.match(r"^(Câu|CHƯƠNG|Chương)\b", nxt)
                        and nxt == nxt.upper()
                    ):
                        title_part = (title_part + " " + nxt).strip()
                        idx += 1
                    else:
                        break
                cur_chapter_title = norm_text(title_part)
                cur_section = "Câu dễ" if cur_chapter_id == 1 else None
                idx += 1
                continue

            # Check Chương 1 section markers
            if re.match(r"^Câu trung bình\b", txt, re.I):
                if active_q:
                    finalize_question(active_q)
                    active_q = None
                in_table = False
                cur_section = "Câu trung bình"
                idx += 1
                continue
            if re.match(r"^Câu khó\b", txt, re.I):
                if active_q:
                    finalize_question(active_q)
                    active_q = None
                in_table = False
                cur_section = "Câu khó"
                idx += 1
                continue

            # Check Câu N
            m_cau = re.match(r"^Câu\s*(\d+)\s*:?$", txt, re.I)
            if m_cau:
                q_num = int(m_cau.group(1))
                if active_q and active_q["prompt"]:
                    finalize_question(active_q)
                    active_q = None
                    in_table = False
                    active_col_bounds = None
                elif active_q and not active_q["prompt"]:
                    # Empty Câu header (like Page 17 Câu 1: followed immediately by Câu 2:)
                    # Keep track of empty question number!
                    paused_q = active_q
                    active_q = None

                pending_q_num = q_num
                pending_q_page = pno
                active_q = start_new_question(q_num, pno)
                idx += 1
                continue

            # Unknown heading? Append to chapter title if before any question, else warn
            if active_q is None and cur_chapter_id in (4, 6, 8, 9, 10, 11) and txt == txt.upper():
                cur_chapter_title = norm_text(cur_chapter_title + " " + txt)
            else:
                print(f"[WARN P{pno}] Unhandled heading: {txt!r}")
            idx += 1
            continue

        # Table row!
        cells = row["cells"]
        joined_row_txt = " ".join(c[4] for c in cells)

        # Check if this row is actually a chapter title inside a cell (e.g., Page 97 Chương 12!)
        if len(cells) == 1 and parse_chapter_num(cells[0][4]) is not None:
            if active_q:
                finalize_question(active_q)
                active_q = None
            in_table = False
            active_col_bounds = None
            pending_q_num = None
            txt = cells[0][4]
            cur_chapter_id = parse_chapter_num(txt)
            cur_chapter_title = norm_text(re.sub(r"^CHƯƠNG\s*\d+\s*[:.\-–]?\s*", "", txt, flags=re.I))
            cur_section = None
            idx += 1
            continue

        # Check if this row is Header 1 ("CÁC LỰA CHỌN | CÁC MỤC | THANG ĐIỂM") or wrapped "MỤC"
        if any("CÁC LỰA CHỌN" in c[4] for c in cells) or joined_row_txt.strip() in ("MỤC", "CÁC MỤC"):
            in_table = True
            idx += 1
            continue

        # Check if this row is Header 2 ("TT | Nội dung lựa chọn | Thuộc mục | TT | Tên mục | ...")
        if any("Nội dung lựa chọn" in c[4] for c in cells):
            in_table = True
            active_col_bounds = detect_table_columns(cells)
            idx += 1
            continue

        # Check if this row is a wrapped Header 2 continuation across page break (e.g. "mục mục phân loại đúng")
        if in_table and all(
            c[4].strip().lower() in ("mục", "phân loại đúng", "loại đúng", "đúng")
            for c in cells
        ) and not any(c[4].strip().isdigit() for c in cells):
            idx += 1
            continue

        # If we're inside a table and this row looks like a table data row
        if in_table and active_col_bounds:
            # Check if a new Câu header or H or K/M appeared (ending the table)
            c0 = cells[0][4].strip()
            # Table rows start with a..i (left TT) or 0..9 in target, AND NOT H/Đ/T1/T2/T3/K/M
            is_q_marker = c0 in ("H", "Đ", "T1", "T2", "T3", "K", "M") or re.match(r"^Câu\s*\d+", c0)
            if not is_q_marker and active_q is not None:
                row_dict = {}
                for cell in cells:
                    col_name = assign_cell_to_col(cell, active_col_bounds)
                    if col_name:
                        row_dict[col_name] = (row_dict.get(col_name, "") + " " + cell[4]).strip()
                if row_dict.get("tt_left") or row_dict.get("content") or row_dict.get("cat_name"):
                    # If no tt_left and no tt_right, this is a page-break continuation of the previous table_row!
                    if (
                        not row_dict.get("tt_left")
                        and not row_dict.get("tt_right")
                        and active_q["table_rows"]
                    ):
                        prev_r = active_q["table_rows"][-1]
                        for k, v in row_dict.items():
                            if v:
                                prev_r[k] = (prev_r.get(k, "") + " " + v).strip()
                    else:
                        active_q["table_rows"].append(row_dict)
                    idx += 1
                    continue
                else:
                    in_table = False
            else:
                in_table = False

        # Normal question row: 1 or 2 cells
        # Check if single cell with Câu N
        if len(cells) == 1 and re.match(r"^Câu\s*(\d+)\s*:?$", cells[0][4].strip(), re.I):
            q_num = int(re.match(r"^Câu\s*(\d+)", cells[0][4].strip(), re.I).group(1))
            if active_q and active_q["prompt"]:
                finalize_question(active_q)
            active_q = start_new_question(q_num, pno)
            in_table = False
            idx += 1
            continue

        # Determine label & value
        label = ""
        val = ""
        row_x = cells[0][0]
        val_x = cells[1][0] if len(cells) >= 2 else cells[0][0]

        if len(cells) >= 2:
            c0 = cells[0][4].strip()
            c1 = " ".join(c[4] for c in cells[1:]).strip()
            if c0 in ("H", "Đ", "T1", "T2", "T3", "K", "M"):
                label = c0
                val = c1
            else:
                # Unlabeled continuation or unlabeled option
                val = (c0 + " " + c1).strip()
        else:
            c0 = cells[0][4].strip()
            m_lbl = re.match(r"^(H|Đ|T1|T2|T3|K|M)\s+(.*)$", c0)
            if m_lbl:
                label = m_lbl.group(1)
                val = m_lbl.group(2).strip()
            elif c0 in ("H", "Đ", "T1", "T2", "T3", "K", "M"):
                label = c0
                val = ""
            else:
                val = c0

        # Handle Page 17 embedded block & orphan H (like Chương 12 Câu 1!)
        if label == "H":
            if active_q is None:
                # Orphan H right after chapter header (e.g., Chương 12 Câu 1!)
                active_q = start_new_question(1, pno, base_x=val_x)
            elif active_q["prompt"]:
                # Another H appeared while active_q already has a prompt!
                # Check if active_q is incomplete (e.g., Page 17 Câu 2 had only Đ and T1, and paused_q was Câu 1!)
                if paused_q is not None and not paused_q["prompt"] and active_q["last_field"] in ("Đ", "T1", "T2"):
                    # Swap: pause active_q (Câu 2), resume paused_q (Câu 1) with this embedded H!
                    paused_q, active_q = active_q, paused_q
                    active_q["base_x"] = val_x
                    active_q["sourcePage"] = pno
                else:
                    # Previous question had no Câu N+1 header before this new H; finalize it and start next number
                    next_num = (active_q["questionNumber"] or 0) + 1
                    finalize_question(active_q)
                    active_q = start_new_question(next_num, pno, base_x=val_x)
            else:
                active_q["base_x"] = val_x

            active_q["prompt"] = val
            active_q["last_field"] = "H"
            active_q["last_row_pno"] = pno
            idx += 1
            continue

        # Check if we are returning from the embedded Page 17 Câu 1 back to paused_q (Câu 2)!
        if (
            paused_q is not None
            and paused_q["prompt"]
            and active_q is not None
            and active_q.get("base_x") is not None
            and paused_q.get("base_x") is not None
            and abs(val_x - paused_q["base_x"]) < abs(val_x - active_q["base_x"])
            and active_q["last_field"] in ("K", "M", "T3")
        ):
            finalize_question(active_q)
            active_q = paused_q
            paused_q = None

        if active_q is None:
            print(f"[WARN P{pno}] Row outside any question: label={label!r} val={val!r}")
            idx += 1
            continue

        if label == "Đ":
            m_fill = re.match(r"^\{(.+)\}$", val.strip())
            if m_fill:
                active_q["fill_answer"] = m_fill.group(1)
            else:
                active_q["raw_options"].append(val)
            active_q["last_field"] = "Đ"
            active_q["last_row_pno"] = pno
        elif label in ("T1", "T2", "T3"):
            active_q["raw_options"].append(val)
            active_q["last_field"] = label
            active_q["last_row_pno"] = pno
        elif label == "K":
            if val.strip().isdigit():
                active_q["difficulty"] = int(val.strip())
            active_q["last_field"] = "K"
            active_q["last_row_pno"] = pno
        elif label == "M":
            if val.strip().isdigit():
                active_q["level"] = int(val.strip())
            active_q["last_field"] = "M"
            active_q["last_row_pno"] = pno
        else:
            # No label: either continuation of prompt/option (page break or lowercase wrap) or unlabeled option (like Ch1 Q12 "Thuốc tiền chất")
            if active_q["last_field"] == "H" and not active_q["raw_options"] and active_q["fill_answer"] is None:
                active_q["prompt"] = (active_q["prompt"] + " " + val).strip()
            elif active_q["last_field"] in ("Đ", "T1", "T2", "T3"):
                is_page_wrap = pno != active_q.get("last_row_pno")
                starts_lower = bool(val) and val[0].islower()
                if active_q["raw_options"] and (is_page_wrap or starts_lower):
                    active_q["raw_options"][-1] = (active_q["raw_options"][-1] + " " + val).strip()
                else:
                    active_q["raw_options"].append(val)
            else:
                # Continuation after page break for prompt if before Đ
                if active_q["last_field"] is None:
                    active_q["prompt"] = (active_q["prompt"] + " " + val).strip()
                else:
                    print(f"[WARN P{pno}] Unlabeled row in Q{active_q['questionNumber']} after {active_q['last_field']}: {val!r}")
            active_q["last_row_pno"] = pno

        idx += 1

    if active_q:
        finalize_question(active_q)
    if paused_q:
        finalize_question(paused_q)

    # Sort questions? Wait: on Page 17, Câu 1 finished AFTER Câu 2 started, so swap if Q2 preceded Q1 in same chapter!
    for i in range(len(questions) - 1):
        if (
            questions[i]["chapterId"] == questions[i + 1]["chapterId"]
            and questions[i]["section"] == questions[i + 1]["section"]
            and questions[i]["sourcePage"] == questions[i + 1]["sourcePage"]
            and questions[i]["questionNumber"] > questions[i + 1]["questionNumber"]
        ):
            questions[i], questions[i + 1] = questions[i + 1], questions[i]

    for i, q in enumerate(questions, 1):
        q["id"] = i
        # Targeted fixes for defective options/answers in source PDF
        key = (q["chapterId"], q["section"], q["questionNumber"])
        if key == (1, "Câu khó", 5) and len(q["options"]) == 4 and q["options"][3] == "3":
            q["options"][3] = "5"
        elif key == (4, None, 15) and q["options"] and q["options"][0].startswith("4:"):
            q["options"][0] = "4"
            q["correctAnswers"] = ["4"]
            q["explanation"] = "4 loại nhãn: nhãn bao bì tiếp xúc trực tiếp, nhãn bao bì trung gian, nhãn bao bì ngoài, nhãn phụ"
        elif key == (10, None, 18) and len(q["options"]) == 4 and q["options"][2] == q["options"][3]:
            q["options"][3] = "Quản lý chất lượng dược liệu, thuốc cổ truyền trong quá trình kinh doanh, lưu hành và sử dụng"
        elif key == (11, None, 18) and len(q["options"]) == 4 and q["options"][0] == q["options"][1]:
            q["options"][1] = "Áp dụng tiêu chuẩn chất lượng thuốc, nguyên liệu làm thuốc"

    os.makedirs(os.path.dirname(OUTPUT_JSON), exist_ok=True)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(questions, f, ensure_ascii=False, indent=2)

    print(f"Saved {len(questions)} questions to {OUTPUT_JSON}")

    # Print breakdown
    from collections import Counter
    by_ch = Counter((q["chapterId"], q["chapterTitle"]) for q in questions)
    print("\n--- By Chapter ---")
    for (cid, title), cnt in sorted(by_ch.items()):
        print(f"  Ch{cid:2d}: {cnt:3d} qs | {title}")

    by_type = Counter(q["questionType"] for q in questions)
    print("\n--- By Type ---")
    for t, cnt in by_type.items():
        print(f"  {t}: {cnt}")

    review = [q for q in questions if q["needsReview"]]
    print(f"\nNeeds review: {len(review)}")
    for q in review[:10]:
        print(f"  id={q['id']} Ch{q['chapterId']} Q{q['questionNumber']} P{q['sourcePage']}: {q['warningNote']}")


if __name__ == "__main__":
    main()
