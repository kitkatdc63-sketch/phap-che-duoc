import glob
import json
import re
from collections import Counter
from pypdf import PdfReader

JSON_PATH = r"C:\Users\LENOVO\Desktop\Kiệt (1)\PCD\questions_bank_phap_che_duoc.json"
PDF_GLOB = r"C:\Users\LENOVO\Desktop\Kiệt (1)\PCD\*.pdf"


def main():
    with open(JSON_PATH, encoding="utf-8") as f:
        qs = json.load(f)

    pdfs = glob.glob(PDF_GLOB)
    reader = PdfReader(pdfs[0])

    # Count every H row in raw PDF layout text to cross-check total question count
    raw_h_count = 0
    for pno, page in enumerate(reader.pages, 1):
        txt = page.extract_text(extraction_mode="layout").replace("\u01a3", "ư").replace("\u01a2", "Ư")
        for line in txt.splitlines():
            if re.match(r"^\s*H(?:\s+|$)", line):
                raw_h_count += 1

    print(f"JSON questions: {len(qs)} | Raw PDF 'H' rows: {raw_h_count}")
    errors = []
    warnings = []

    if len(qs) != raw_h_count:
        errors.append(f"Question count mismatch: JSON={len(qs)} vs raw H rows={raw_h_count}")

    # Check global invariants
    leaked_tokens = ["CÁC LỰA CHỌN", "CÁC MỤC", "THANG ĐIỂM", "Số lựa chọn phân loại", "Thuộc mục"]
    for q in qs:
        qid = q["id"]
        ctx = f"id={qid} Ch{q['chapterId']} Q{q['questionNumber']} (P{q['sourcePage']})"

        # Check no legacy ƣ/Ƣ chars anywhere in serialized question
        dump_str = json.dumps(q, ensure_ascii=False)
        if "\u01a3" in dump_str or "\u01a2" in dump_str:
            errors.append(f"{ctx}: Legacy horn char ƣ/Ƣ found!")

        # Check non-empty prompt
        if not q.get("prompt") or len(q["prompt"].strip()) < 5:
            errors.append(f"{ctx}: Empty or too-short prompt: {q.get('prompt')!r}")

        # Check no leaked metadata in prompt / options / correctAnswers
        texts_to_check = [q["prompt"]] + q.get("options", []) + q.get("correctAnswers", [])
        for t in texts_to_check:
            for tok in leaked_tokens:
                if tok in t:
                    errors.append(f"{ctx}: Leaked token {tok!r} in {t!r}")
            if re.search(r"\b[KM]\s+\d+\b", t) and "K 1" in t or "M 1" in t:
                errors.append(f"{ctx}: Possible leaked K/M token in {t!r}")

        qt = q["questionType"]
        if qt == "single_choice":
            opts = q.get("options", [])
            if len(opts) < 2:
                errors.append(f"{ctx}: single_choice has <2 options ({len(opts)})")
            elif len(opts) != 4:
                warnings.append(f"{ctx}: single_choice has {len(opts)} options -> {opts}")
            if not q.get("correctAnswers") or q["correctAnswers"][0] != opts[q["correctIndices"][0]]:
                errors.append(f"{ctx}: correctAnswers mismatch with options/correctIndices")
            if len(set(opts)) != len(opts):
                warnings.append(f"{ctx}: Duplicate option text in {opts}")

        elif qt == "fill_in_blank":
            if not q.get("correctAnswers") or not q["correctAnswers"][0].strip():
                errors.append(f"{ctx}: Empty fill_in_blank answer")

        elif qt in ("true_false_group", "matching", "ordering"):
            items = q.get("items", [])
            cats = q.get("categories", [])
            if not items:
                errors.append(f"{ctx}: Empty items in {qt}")
            if not cats:
                errors.append(f"{ctx}: Empty categories in {qt}")
            for it in items:
                if not it.get("text"):
                    errors.append(f"{ctx}: Empty item text for key {it.get('key')}")
                if not it.get("categoryName"):
                    errors.append(f"{ctx}: Unmapped category for item {it}")
            if len(items) < 2:
                warnings.append(f"{ctx}: Table has only {len(items)} items")
        else:
            errors.append(f"{ctx}: Unknown questionType {qt!r}")

    # Check questionNumber sequence within each (chapterId, section)
    print("\n--- Question Numbering Audit per Chapter/Section ---")
    groups = {}
    for q in qs:
        key = (q["chapterId"], q["section"] or "")
        groups.setdefault(key, []).append(q)

    for (cid, sec), items in sorted(groups.items()):
        nums = [x["questionNumber"] for x in items]
        expected = list(range(1, len(items) + 1))
        if nums != expected:
            # Find missing / duplicate numbers
            cnt = Counter(nums)
            dups = [n for n, c in cnt.items() if c > 1]
            missing = [n for n in range(1, max(nums) + 1) if n not in cnt]
            print(f"  Ch{cid:2d} ({sec or 'main'}): count={len(items)}, min={min(nums)}, max={max(nums)}, dups={dups}, missing={missing}")
        else:
            print(f"  Ch{cid:2d} ({sec or 'main'}): count={len(items)} (1..{len(items)} continuous)")

    print(f"\nErrors ({len(errors)}):")
    for e in errors[:30]:
        print("  ERR:", e)

    print(f"\nWarnings ({len(warnings)}):")
    for w in warnings[:30]:
        print("  WARN:", w)

    # Spot check specific tricky questions
    print("\n--- Spot Checks ---")
    spot_ids = [1, 4, 12, 15, 62, 63, 85, 86, 143, 144, 307, 322, 345]
    by_id = {q["id"]: q for q in qs}
    for sid in spot_ids:
        if sid in by_id:
            q = by_id[sid]
            print(f"[id={q['id']} Ch{q['chapterId']} {q['section'] or ''} Q{q['questionNumber']} P{q['sourcePage']} {q['questionType']}]")
            print(f"  Q: {q['prompt']}")
            if q["questionType"] == "single_choice":
                print(f"  Opts: {q['options']}")
                print(f"  Ans : {q['correctAnswers']}")
            elif q["questionType"] == "fill_in_blank":
                print(f"  Ans : {q['correctAnswers']}")
            else:
                print(f"  Cats: {q.get('categories')}")
                for p in q.get("pairs", []):
                    print(f"    {p['key']}) {p['item']} => {p['match']}")


if __name__ == "__main__":
    main()
