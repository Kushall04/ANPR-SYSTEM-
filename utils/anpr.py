import cv2
import pytesseract
import re
import os

# Tesseract path
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Canonical Indian plate: STATE(2) + DISTRICT(2 digits) + SERIES(letters) + NUMBER(4 digits)
_PLATE_CANON = re.compile(r"^[A-Z]{2}\d{2}[A-Z]{1,3}\d{4}$")
_PLATE_LOOSE = re.compile(r"[A-Z]{2}\d{1,2}[A-Z]{1,3}\d{4}")

_rapid_ocr = None  # lazy singleton: RapidOCR instance or False if unavailable


def clean_text(text):
    return "".join(re.findall(r"[A-Z0-9]", (text or "").upper()))


def _get_rapid_ocr():
    global _rapid_ocr
    if _rapid_ocr is not None:
        return _rapid_ocr if _rapid_ocr is not False else None
    try:
        from rapidocr_onnxruntime import RapidOCR

        _rapid_ocr = RapidOCR()
    except Exception:
        _rapid_ocr = False
        return None
    return _rapid_ocr


def _resize_if_huge(bgr, max_side=1200):
    h, w = bgr.shape[:2]
    if max(h, w) <= max_side:
        return bgr
    scale = max_side / float(max(h, w))
    return cv2.resize(bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)


def _standard_rois(image_bgr):
    rois = []
    h, w = image_bgr.shape[:2]

    bumper = image_bgr[int(h * 0.68) : int(h * 0.93), int(w * 0.25) : int(w * 0.75)]
    band = image_bgr[int(h * 0.45) : int(h * 0.95), int(w * 0.20) : int(w * 0.85)]
    right = image_bgr[int(h * 0.08) : int(h * 0.88), int(w * 0.42) : w]

    for roi in (band, right, image_bgr, bumper):
        if roi is not None and roi.size > 0:
            rois.append(roi)
    return rois


def _variants_gray(gray_u8):
    blur = cv2.GaussianBlur(gray_u8, (3, 3), 0)
    _, th = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return [blur, th]


def _ocr_once(gray_u8, psm, whitelist):
    if whitelist:
        cfg = f"--oem 3 --psm {psm} -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    else:
        cfg = f"--oem 3 --psm {psm}"
    return pytesseract.image_to_string(gray_u8, config=cfg)


def _canon_from_loose_match(m):
    c = m.group(0)
    m2 = re.match(r"^([A-Z]{2})(\d{1,2})([A-Z]{1,3})(\d{4})$", c)
    if not m2:
        return None
    canon = f"{m2.group(1)}{m2.group(2).zfill(2)}{m2.group(3)}{m2.group(4)}"
    if _PLATE_CANON.fullmatch(canon):
        return canon
    return None


def _tokens_from_cleaned(cleaned):
    found = set()
    for m in _PLATE_LOOSE.finditer(cleaned):
        canon = _canon_from_loose_match(m)
        if canon:
            found.add(canon)
    for n in (9, 10):
        if n > len(cleaned):
            continue
        for i in range(0, len(cleaned) - n + 1):
            chunk = cleaned[i : i + n]
            m = _PLATE_LOOSE.fullmatch(chunk)
            if m:
                canon = _canon_from_loose_match(m)
                if canon:
                    found.add(canon)
    return list(found)


def _add_tokens_to_freq(blob, freq, ocr_blobs, seen_blobs):
    if blob and blob not in seen_blobs:
        seen_blobs.add(blob)
        ocr_blobs.append(blob)
    for tok in _tokens_from_cleaned(blob):
        freq[tok] = freq.get(tok, 0) + 1


def _run_pass(rois_bgr, upscale, psm, whitelist, freq, ocr_blobs, seen_blobs):
    for roi in rois_bgr:
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        if upscale:
            gray = cv2.resize(gray, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)

        for variant in _variants_gray(gray):
            raw = _ocr_once(variant, psm=psm, whitelist=whitelist)
            _add_tokens_to_freq(clean_text(raw), freq, ocr_blobs, seen_blobs)
        if freq:
            return
    return


def _rapidocr_pass(image_path, freq, ocr_blobs, seen_blobs, boosted_tokens):
    """RapidOCR reads small plate text inside screenshots better than Tesseract."""
    reader = _get_rapid_ocr()
    if reader is None:
        return
    try:
        bgr = cv2.imread(image_path)
        if bgr is None:
            return
        bgr = _resize_if_huge(bgr, max_side=960)
        result, _ = reader(bgr)
    except Exception:
        return
    if not result:
        return
    for item in result:
        if len(item) < 2:
            continue
        text = item[1]
        blob = clean_text(text)
        _add_tokens_to_freq(blob, freq, ocr_blobs, seen_blobs)
        for tok in _tokens_from_cleaned(blob):
            boosted_tokens.add(tok)


def detect_and_recognize_plate(image_path):
    if not os.path.exists(image_path):
        return {"plate": "", "confidence": 0, "is_valid": False, "candidates": [], "ocr_blobs": []}

    img = cv2.imread(image_path)
    if img is None:
        return {"plate": "", "confidence": 0, "is_valid": False, "candidates": [], "ocr_blobs": []}

    img = _resize_if_huge(img)
    rois = _standard_rois(img)

    freq = {}
    ocr_blobs = []
    seen_blobs = set()

    # Fast Tesseract (common clean photos)
    _run_pass(rois, upscale=False, psm=7, whitelist=True, freq=freq, ocr_blobs=ocr_blobs, seen_blobs=seen_blobs)
    if not freq:
        _run_pass(rois, upscale=False, psm=7, whitelist=False, freq=freq, ocr_blobs=ocr_blobs, seen_blobs=seen_blobs)

    boosted = set()
    _rapidocr_pass(image_path, freq, ocr_blobs, seen_blobs, boosted)
    for tok in boosted:
        freq[tok] = freq.get(tok, 0) + 3

    # Deeper Tesseract only if still nothing plate-like
    if not freq:
        _run_pass(rois, upscale=False, psm=6, whitelist=True, freq=freq, ocr_blobs=ocr_blobs, seen_blobs=seen_blobs)
    if not freq:
        _run_pass(rois, upscale=True, psm=7, whitelist=True, freq=freq, ocr_blobs=ocr_blobs, seen_blobs=seen_blobs)
    if not freq:
        _run_pass(rois, upscale=True, psm=6, whitelist=False, freq=freq, ocr_blobs=ocr_blobs, seen_blobs=seen_blobs)

    merged = "".join(ocr_blobs)
    for tok in _tokens_from_cleaned(merged):
        freq[tok] = freq.get(tok, 0) + 1

    candidates = list(freq.keys())
    if not candidates:
        print("[ANPR] No OCR candidate found")
        return {"plate": "", "confidence": 0, "is_valid": False, "candidates": [], "ocr_blobs": ocr_blobs}

    def rank_key(t):
        hits = freq.get(t, 0)
        preferred_len = 1 if len(t) == 10 else 0
        rapid = 1 if t in boosted else 0
        return (rapid, hits, preferred_len)

    candidates.sort(key=rank_key, reverse=True)
    best = candidates[0]
    is_valid = bool(_PLATE_CANON.fullmatch(best))

    top_hits = freq[best]
    confidence = int(min(95, 55 + top_hits * 15 + min(20, len(candidates) * 2)))

    print("[ANPR] OCR candidates:", candidates)
    return {
        "plate": best,
        "confidence": confidence,
        "is_valid": is_valid,
        "candidates": candidates,
        "ocr_blobs": ocr_blobs,
    }
