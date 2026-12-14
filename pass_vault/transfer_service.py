# -*- coding: utf-8 -*-
"""Browser CSV (Chrome/Edge/Firefox) import, category Excel (.xlsx)/CSV export & URL safety helpers."""

import csv
import datetime
import io
import os
import re
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
from typing import Any, Dict, List, Optional, Tuple
from xml.sax.saxutils import escape


class VaultTransferService:
    """Safe offline browser credential importer, Excel (.xlsx) exporter, and URL sanitizer."""

    MAX_IMPORT_BYTES = 10 * 1024 * 1024
    MAX_XLSX_XML_BYTES = 15 * 1024 * 1024
    _FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")

    @staticmethod
    def sanitize_open_url(raw_url: str) -> str:
        """Validates and normalizes a URL for safe browser launch (http/https only)."""
        cleaned = (raw_url or "").strip()
        if not cleaned or any(ch in cleaned for ch in ("\r", "\n", "\x00")):
            raise ValueError("Website URL is empty or contains invalid characters.")
        if "://" not in cleaned:
            if cleaned.startswith("//"):
                raise ValueError("Protocol-relative URLs are not allowed.")
            head = cleaned.split("/", 1)[0]
            if ":" in head:
                scheme_part, after_colon = head.split(":", 1)
                if not after_colon.isdigit():
                    raise ValueError(f"Unsupported or unsafe URL scheme: {scheme_part.lower()}")
            cleaned = f"https://{cleaned}"
        parsed = urllib.parse.urlsplit(cleaned)
        if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
            raise ValueError("Only valid http:// or https:// web URLs can be opened.")
        return urllib.parse.urlunsplit((parsed.scheme.lower(), parsed.netloc, parsed.path, parsed.query, parsed.fragment))

    @classmethod
    def sanitize_spreadsheet_cell(cls, value: Any) -> str:
        """Neutralizes spreadsheet formula injection prefixes for CSV exports."""
        text = str(value if value is not None else "")
        if text and text[0] in cls._FORMULA_PREFIXES:
            return "'" + text
        return text

    @classmethod
    def unsanitize_csv_cell(cls, value: Any) -> str:
        """Restores Pass.py CSV cells prefixed with an anti-formula single quote back to original values."""
        text = str(value if value is not None else "")
        if len(text) >= 2 and text[0] == "'" and text[1] in cls._FORMULA_PREFIXES:
            return text[1:]
        return text

    @staticmethod
    def _clean_text(value: Any, max_len: int = 2000) -> str:
        return str(value if value is not None else "").replace("\x00", "").strip()[:max_len]

    @staticmethod
    def _title_from_url(url: str) -> str:
        raw = (url or "").strip()
        if not raw:
            return "Imported Account"
        candidate = raw if "://" in raw else f"https://{raw}"
        host = urllib.parse.urlsplit(candidate).netloc or raw.split("/")[0]
        host = host.split("@")[-1].split(":")[0]
        if host.startswith("www."):
            host = host[4:]
        return host or "Imported Account"

    @staticmethod
    def _epoch_ms_to_date(val: str) -> str:
        raw = (val or "").strip()
        if not raw:
            return ""
        try:
            if raw.isdigit():
                num = int(raw)
                sec = num / 1000.0 if num > 10_000_000_000 else float(num)
                return datetime.datetime.fromtimestamp(sec).date().isoformat()
            datetime.date.fromisoformat(raw[:10])
            return raw[:10]
        except Exception:
            return ""

    @staticmethod
    def _infer_email_mode(row_mode: str, username: str, email: str) -> Tuple[str, str]:
        mode = (row_mode or "").strip().lower()
        uname = username.strip()
        em = email.strip()
        if mode in ("none", "same_as_username", "custom"):
            return (mode, em if mode == "custom" else "")
        if em and uname and em.lower() == uname.lower():
            return ("same_as_username", "")
        if em:
            return ("custom", em)
        if uname and "@" in uname and "." in uname.split("@", 1)[-1]:
            return ("same_as_username", "")
        return ("none", "")

    @staticmethod
    def _infer_phone_mode(row_mode: str, username: str, phone: str) -> Tuple[str, str]:
        mode = (row_mode or "").strip().lower()
        uname = username.strip()
        ph = phone.strip()
        if mode in ("none", "same_as_username", "custom"):
            return (mode, ph if mode == "custom" else "")
        if ph and uname and ph == uname:
            return ("same_as_username", "")
        if ph:
            return ("custom", ph)
        return ("none", "")

    @staticmethod
    def entry_dedup_key(entry: Dict[str, Any]) -> Tuple[str, str, str]:
        site = VaultTransferService._title_from_url(str(entry.get("site_url", ""))).lower() if entry.get("site_url") else ""
        title_or_site = site or str(entry.get("title", "")).strip().lower()
        return (
            title_or_site,
            str(entry.get("username", "")).strip().lower(),
            str(entry.get("password", "")),
        )

    @classmethod
    def _parse_xlsx_rows(cls, file_path: str) -> List[Dict[str, str]]:
        """Reads the first worksheet from a standard .xlsx archive safely in pure Python."""
        with zipfile.ZipFile(file_path, "r") as zf:
            names = set(zf.namelist())
            shared_strings: List[str] = []
            if "xl/sharedStrings.xml" in names:
                info = zf.getinfo("xl/sharedStrings.xml")
                if info.file_size > cls.MAX_XLSX_XML_BYTES:
                    raise ValueError("Spreadsheet sharedStrings.xml exceeds safety size limit.")
                root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
                for si in root:
                    parts = [elem.text or "" for elem in si.iter() if elem.tag.endswith("}t") or elem.tag == "t"]
                    shared_strings.append("".join(parts))

            sheet_candidates = sorted(n for n in names if re.match(r"^xl/worksheets/sheet\d+\.xml$", n))
            if not sheet_candidates:
                raise ValueError("No worksheet found inside the Excel (.xlsx) file.")
            sheet_name = "xl/worksheets/sheet1.xml" if "xl/worksheets/sheet1.xml" in names else sheet_candidates[0]
            info = zf.getinfo(sheet_name)
            if info.file_size > cls.MAX_XLSX_XML_BYTES:
                raise ValueError("Worksheet XML exceeds safety size limit.")
            root = ET.fromstring(zf.read(sheet_name))

            def _col_index(cell_ref: str) -> int:
                letters = "".join(ch for ch in cell_ref if ch.isalpha()).upper()
                idx = 0
                for ch in letters:
                    idx = idx * 26 + (ord(ch) - ord("A") + 1)
                return max(0, idx - 1)

            table_rows: List[List[str]] = []
            for row_el in root.iter():
                if not (row_el.tag.endswith("}row") or row_el.tag == "row"):
                    continue
                vals: Dict[int, str] = {}
                max_col = -1
                seq_col = 0
                for cell in row_el:
                    if not (cell.tag.endswith("}c") or cell.tag == "c"):
                        continue
                    ref = cell.attrib.get("r", "")
                    col_i = _col_index(ref) if ref else seq_col
                    seq_col = col_i + 1
                    ctype = cell.attrib.get("t", "")
                    cell_text = ""
                    if ctype == "inlineStr":
                        cell_text = "".join(el.text or "" for el in cell.iter() if el.tag.endswith("}t") or el.tag == "t")
                    elif ctype == "s":
                        v_el = next((el for el in cell if el.tag.endswith("}v") or el.tag == "v"), None)
                        if v_el is not None and v_el.text and v_el.text.strip().isdigit():
                            s_idx = int(v_el.text.strip())
                            if 0 <= s_idx < len(shared_strings):
                                cell_text = shared_strings[s_idx]
                    else:
                        v_el = next((el for el in cell if el.tag.endswith("}v") or el.tag == "v"), None)
                        if v_el is not None and v_el.text is not None:
                            cell_text = v_el.text
                    vals[col_i] = cell_text
                    if col_i > max_col:
                        max_col = col_i
                if max_col >= 0:
                    table_rows.append([vals.get(i, "") for i in range(max_col + 1)])

        if len(table_rows) < 2:
            return []
        headers = [h.strip().lower() for h in table_rows[0]]
        dict_rows: List[Dict[str, str]] = []
        for r in table_rows[1:]:
            if not any(cell.strip() for cell in r):
                continue
            item = {headers[i]: (r[i] if i < len(r) else "") for i in range(len(headers)) if headers[i]}
            dict_rows.append(item)
        return dict_rows

    @classmethod
    def _parse_csv_rows(cls, file_path: str) -> List[Dict[str, str]]:
        with open(file_path, "r", encoding="utf-8-sig", newline="") as fh:
            raw_text = fh.read(cls.MAX_IMPORT_BYTES + 1)
        if len(raw_text.encode("utf-8")) > cls.MAX_IMPORT_BYTES:
            raise ValueError("Import file is too large (max 10 MB).")
        if not raw_text.strip():
            return []
        reader = csv.DictReader(io.StringIO(raw_text))
        if not reader.fieldnames:
            raise ValueError("CSV file has no header row.")
        rows: List[Dict[str, str]] = []
        for raw_row in reader:
            cleaned = {str(k).strip().lower(): str(v or "") for k, v in raw_row.items() if k is not None}
            if any(v.strip() for v in cleaned.values()):
                rows.append(cleaned)
        return rows

    @classmethod
    def parse_import_file(
        cls,
        file_path: str,
        source: str = "auto",
        default_category: str = "General",
        default_person_id: str = "1",
    ) -> Tuple[List[Dict[str, Any]], str]:
        """Parses Chrome, Edge, Firefox CSV or Pass.py XLSX/CSV into entry dictionaries."""
        if not os.path.isfile(file_path):
            raise FileNotFoundError("Selected import file does not exist.")
        if os.path.getsize(file_path) > cls.MAX_IMPORT_BYTES:
            raise ValueError("Import file must not exceed 10 MB.")

        ext = os.path.splitext(file_path.lower())[1]
        if ext == ".xlsx":
            raw_rows = cls._parse_xlsx_rows(file_path)
            detected = "Pass.py Excel"
        elif ext in (".csv", ".txt"):
            raw_rows = cls._parse_csv_rows(file_path)
            detected = ""
        else:
            raise ValueError("Please select a .csv (Chrome/Edge/Firefox) or .xlsx (Excel) file.")

        if not raw_rows:
            return ([], detected or "Empty")

        keys = set(raw_rows[0].keys())
        if not detected:
            if source in ("chrome", "edge"):
                detected = "Chrome / Edge CSV"
            elif source == "firefox":
                detected = "Firefox CSV"
            elif "httprealm" in keys or "formactionorigin" in keys or "timecreated" in keys:
                detected = "Firefox CSV"
            elif "email mode" in keys or "email_mode" in keys or "phone mode" in keys or "phone_mode" in keys or "category" in keys:
                detected = "Pass.py CSV"
            elif "name" in keys and "url" in keys and "password" in keys:
                detected = "Chrome / Edge CSV"
            else:
                detected = "Generic CSV"

        is_passpy_csv = detected == "Pass.py CSV"

        def _val(raw_v: Any) -> str:
            txt = str(raw_v if raw_v is not None else "")
            return cls.unsanitize_csv_cell(txt) if is_passpy_csv else txt

        entries: List[Dict[str, Any]] = []
        today = datetime.date.today().isoformat()
        for row in raw_rows:
            url = cls._clean_text(_val(row.get("url") or row.get("website") or row.get("site_url") or row.get("origin")), 500)
            username = cls._clean_text(_val(row.get("username") or row.get("user") or row.get("login")), 300)
            password = _val(row.get("password") or row.get("pass") or "").replace("\x00", "")
            raw_title = cls._clean_text(_val(row.get("title") or row.get("name")), 200)
            title = raw_title or cls._title_from_url(url)
            if not password and not username and not url:
                continue

            raw_phone = cls._clean_text(_val(row.get("phone") or row.get("mobile")), 120)
            raw_phone_mode = cls._clean_text(_val(row.get("phone mode") or row.get("phone_mode")), 40)
            phone_mode, final_phone = cls._infer_phone_mode(raw_phone_mode, username, raw_phone)

            raw_email = cls._clean_text(_val(row.get("email")), 300)
            raw_mode = cls._clean_text(_val(row.get("email mode") or row.get("email_mode")), 40)
            email_mode, final_email = cls._infer_email_mode(raw_mode, username, raw_email)

            notes = cls._clean_text(_val(row.get("notes") or row.get("note")), 4000)
            category = cls._clean_text(_val(row.get("category")), 120) or default_category
            raw_tags = cls._clean_text(_val(row.get("tags")), 500)
            tags = [t.strip() for t in raw_tags.replace("،", ",").split(",") if t.strip()]
            fav_raw = cls._clean_text(_val(row.get("favorite") or row.get("is_favorite")), 20).lower()
            is_fav = fav_raw in ("1", "true", "yes", "★")
            created_at = (
                cls._epoch_ms_to_date(row.get("created date") or row.get("created_at") or row.get("timecreated") or "")
                or today
            )

            entries.append({
                "title": title,
                "site_url": url,
                "username": username,
                "phone_mode": phone_mode,
                "phone": final_phone,
                "email_mode": email_mode,
                "username_is_email": email_mode == "same_as_username",
                "email": final_email,
                "password": password,
                "category": category,
                "person_id": default_person_id,
                "tags": tags,
                "notes": notes,
                "created_at": created_at,
                "is_favorite": is_fav,
            })

        return (entries, detected)

    @classmethod
    def _build_export_table(
        cls,
        entries: List[Dict[str, Any]],
        people: List[Dict[str, str]],
    ) -> Tuple[List[str], List[List[str]]]:
        people_map = {str(p["id"]): p["name"] for p in people}
        headers = [
            "Title",
            "Username",
            "Phone Mode",
            "Phone",
            "Email Mode",
            "Email",
            "Password",
            "Website",
            "Category",
            "Person",
            "Tags",
            "Notes",
            "Favorite",
            "Created Date",
        ]
        rows: List[List[str]] = []
        for e in entries:
            pmode = str(e.get("phone_mode") or ("custom" if e.get("phone") else "none"))
            phone_val = str(e.get("phone", "")) if pmode == "custom" else ""
            mode = str(e.get("email_mode") or ("same_as_username" if e.get("username_is_email") else ("custom" if e.get("email") else "none")))
            email_val = str(e.get("email", "")) if mode == "custom" else ""
            rows.append([
                str(e.get("title", "")),
                str(e.get("username", "")),
                pmode,
                phone_val,
                mode,
                email_val,
                str(e.get("password", "")),
                str(e.get("site_url", "")),
                str(e.get("category", "")),
                people_map.get(str(e.get("person_id", "")), "Me"),
                ", ".join(e.get("tags", [])),
                str(e.get("notes", "")),
                "Yes" if e.get("is_favorite") else "No",
                str(e.get("created_at", "")),
            ])
        return headers, rows

    @staticmethod
    def _col_letter(idx_one_based: int) -> str:
        res = []
        n = idx_one_based
        while n > 0:
            n, rem = divmod(n - 1, 26)
            res.append(chr(ord("A") + rem))
        return "".join(reversed(res))

    @classmethod
    def export_excel_xlsx(
        cls,
        file_path: str,
        entries: List[Dict[str, Any]],
        people: List[Dict[str, str]],
    ) -> int:
        """Exports selected entries to a clean styled .xlsx workbook using pure Python stdlib."""
        headers, rows = cls._build_export_table(entries, people)
        all_rows = [headers] + rows

        col_widths: List[float] = []
        for c_idx, h in enumerate(headers):
            max_len = len(h)
            for r in rows:
                cell_len = max((len(line) for line in str(r[c_idx]).splitlines()), default=0)
                if cell_len > max_len:
                    max_len = cell_len
            width = min(44, max(12, max_len + 3))
            if h == "Password":
                width = min(32, max(16, max_len + 2))
            col_widths.append(float(width))

        cols_xml = "".join(
            f'<col min="{i}" max="{i}" width="{w:.1f}" customWidth="1"/>'
            for i, w in enumerate(col_widths, start=1)
        )

        sheet_rows_xml: List[str] = []
        for r_idx, row_vals in enumerate(all_rows, start=1):
            style_id = "1" if r_idx == 1 else "2"
            cells: List[str] = []
            for c_idx, raw_val in enumerate(row_vals, start=1):
                ref = f"{cls._col_letter(c_idx)}{r_idx}"
                safe_txt = escape(raw_val).replace("\r\n", "\n").replace("\r", "\n")
                cells.append(
                    f'<c r="{ref}" t="inlineStr" s="{style_id}"><is><t xml:space="preserve">{safe_txt}</t></is></c>'
                )
            sheet_rows_xml.append(f'<row r="{r_idx}">{"".join(cells)}</row>')

        last_ref = f"{cls._col_letter(len(headers))}{len(all_rows)}"
        worksheet_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<dimension ref="A1:{last_ref}"/>'
            '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
            '<sheetFormatPr defaultRowHeight="20"/>'
            f'<cols>{cols_xml}</cols>'
            f'<sheetData>{"".join(sheet_rows_xml)}</sheetData>'
            '</worksheet>'
        )

        styles_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<fonts count="2">'
            '<font><sz val="11"/><color rgb="FF0F172A"/><name val="Calibri"/></font>'
            '<font><b/><sz val="11"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>'
            '</fonts>'
            '<fills count="3">'
            '<fill><patternFill patternType="none"/></fill>'
            '<fill><patternFill patternType="gray125"/></fill>'
            '<fill><patternFill patternType="solid"><fgColor rgb="FF059669"/><bgColor indexed="64"/></patternFill></fill>'
            '</fills>'
            '<borders count="2">'
            '<border><left/><right/><top/><bottom/><diagonal/></border>'
            '<border>'
            '<left style="thin"><color rgb="FFE2E8F0"/></left>'
            '<right style="thin"><color rgb="FFE2E8F0"/></right>'
            '<top style="thin"><color rgb="FFE2E8F0"/></top>'
            '<bottom style="thin"><color rgb="FFE2E8F0"/></bottom>'
            '<diagonal/>'
            '</border>'
            '</borders>'
            '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
            '<cellXfs count="3">'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>'
            '<xf numFmtId="0" fontId="1" fillId="2" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment vertical="center"/></xf>'
            '<xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment vertical="center"/></xf>'
            '</cellXfs>'
            '</styleSheet>'
        )

        content_types_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            '</Types>'
        )

        root_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>'
        )

        workbook_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Pass.py Vault" sheetId="1" r:id="rId1"/></sheets>'
            '</workbook>'
        )

        workbook_rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            '</Relationships>'
        )

        parent = os.path.dirname(os.path.abspath(file_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with zipfile.ZipFile(file_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", content_types_xml.encode("utf-8"))
            zf.writestr("_rels/.rels", root_rels_xml.encode("utf-8"))
            zf.writestr("xl/workbook.xml", workbook_xml.encode("utf-8"))
            zf.writestr("xl/_rels/workbook.xml.rels", workbook_rels_xml.encode("utf-8"))
            zf.writestr("xl/styles.xml", styles_xml.encode("utf-8"))
            zf.writestr("xl/worksheets/sheet1.xml", worksheet_xml.encode("utf-8"))
        return len(rows)

    @classmethod
    def export_csv(
        cls,
        file_path: str,
        entries: List[Dict[str, Any]],
        people: List[Dict[str, str]],
    ) -> int:
        headers, rows = cls._build_export_table(entries, people)
        parent = os.path.dirname(os.path.abspath(file_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(file_path, "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(headers)
            for row in rows:
                writer.writerow([cls.sanitize_spreadsheet_cell(cell) for cell in row])
        return len(rows)
