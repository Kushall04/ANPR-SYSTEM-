import re
from difflib import SequenceMatcher


class PlateTextProcessor:
    """Encapsulates plate text cleanup and OCR token extraction."""

    def __init__(self):
        self._plate_pattern = re.compile(r"[A-Z]{2}\d{2}[A-Z]{1,3}\d{4}")
        self._swaps = {
            "0": "O",
            "O": "0",
            "1": "I",
            "I": "1",
            "2": "Z",
            "Z": "2",
            "5": "S",
            "S": "5",
            "8": "B",
            "B": "8",
            "6": "G",
            "G": "6",
        }
        self._ui_markers = (
            "ANPR",
            "SCANRESULT",
            "ACCESSDENIED",
            "ACCESSALLOWED",
            "RECOGNITIONDETAILS",
            "PLATENUMBER",
            "NOTREGISTERED",
            "NEWSCAN",
            "SCANPLATE",
            "VEHICLE",
        )

    def normalize(self, text):
        return re.sub(r"[^A-Z0-9]", "", (text or "").upper())

    def generate_variants(self, plate):
        plate = self.normalize(plate)
        if not plate:
            return set()

        variants = {plate}
        for i, ch in enumerate(plate):
            if ch in self._swaps:
                variants.add(plate[:i] + self._swaps[ch] + plate[i + 1 :])
        return variants

    def plate_tokens_from_ocr_blobs(self, ocr_blobs):
        if not ocr_blobs:
            return []
        merged = "".join(self.normalize(b) for b in ocr_blobs if b)
        found = set(self._plate_pattern.findall(merged))
        for size in (9, 10):
            for i in range(0, max(0, len(merged) - size + 1)):
                chunk = merged[i : i + size]
                if self._plate_pattern.fullmatch(chunk):
                    found.add(chunk)
        return list(found)

    def looks_like_ui_screenshot(self, ocr_blobs):
        merged = self.normalize("".join(ocr_blobs or []))
        if len(merged) < 30:
            return False
        return any(marker in merged for marker in self._ui_markers)


class VehicleMatcher:
    """Matches OCR outputs against registered vehicles."""

    def __init__(self, plate_processor):
        self.plate_processor = plate_processor

    def plate_similarity(self, a, b):
        return SequenceMatcher(
            None, self.plate_processor.normalize(a), self.plate_processor.normalize(b)
        ).ratio()

    def find_matching_vehicle(self, db, plate_text, candidates):
        rows = db.execute("SELECT * FROM vehicles").fetchall()
        if not rows:
            return None

        normalized_inputs = [self.plate_processor.normalize(plate_text)] + [
            self.plate_processor.normalize(c) for c in candidates
        ]
        normalized_inputs = [x for x in normalized_inputs if 8 <= len(x) <= 11]

        expanded_inputs = []
        seen_inputs = set()
        for entry in normalized_inputs:
            for v in self.plate_processor.generate_variants(entry):
                if v not in seen_inputs:
                    seen_inputs.add(v)
                    expanded_inputs.append(v)

        # 1) Exact normalized match
        for entry in expanded_inputs:
            for row in rows:
                if self.plate_processor.normalize(row["plate_number"]) == entry:
                    return row

        # 2) Fuzzy match for OCR drift (O/0, B/8, etc.)
        best_vehicle = None
        best_score = 0.0
        for entry in expanded_inputs:
            for row in rows:
                target = self.plate_processor.normalize(row["plate_number"])
                if abs(len(entry) - len(target)) > 2:
                    continue
                score = self.plate_similarity(entry, target)
                if score > best_score:
                    best_score = score
                    best_vehicle = row

        if best_vehicle and best_score >= 0.84:
            return best_vehicle

        return None
