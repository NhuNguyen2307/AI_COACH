"""repair_yaml_encoding.py — sửa file YAML bị hỏng bảng mã (tiếng Việt thành 'Ä', 'á»', ký tự #x0090...).

TRIỆU CHỨNG:  yaml.reader.ReaderError: unacceptable character #x0090: special characters are not allowed
NGUYÊN NHÂN:  file UTF-8 bị một công cụ đọc như bảng mã ANSI (PowerShell 5.1 Get-Content/Set-Content không có -Encoding UTF8,
              hoặc trình soạn thảo mở sai bảng mã) rồi ghi lại bằng UTF-8: chữ 'Đ' (byte C4 90) thành 'Ä' + ký tự C1 U+0090.
CÁCH SỬA:     đảo ngược đúng phép biến đổi đó theo từng dòng, thử cp1258 rồi cp1252; chỉ ghi khi file mới ĐỌC ĐƯỢC bằng yaml.safe_load.

Dùng:  python assessment\\tools\\repair_yaml_encoding.py [đường_dẫn.yaml]     (mặc định config\\system_config.yaml)
Luôn tạo bản sao lưu <tên>.mojibake.bak trước khi ghi. Nếu không sửa được: git log --oneline -- <file> rồi git checkout <commit> -- <file>.
"""
import shutil
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
TARGET = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "config" / "system_config.yaml"


def to_bytes(line: str, enc: str) -> bytes:
    out = bytearray()
    for ch in line:
        try:
            out += ch.encode(enc)
        except UnicodeEncodeError:
            if ord(ch) < 256:            # ký tự C1 (vd U+0090) từng là byte không ánh xạ
                out.append(ord(ch))
            else:
                raise
    return bytes(out)


def fix_text(text: str, enc: str):
    fixed, n_changed = [], 0
    for line in text.splitlines(keepends=True):
        if all(ord(c) < 128 for c in line):
            fixed.append(line)
            continue
        try:
            new = to_bytes(line, enc).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            fixed.append(line)           # dòng này không (còn) bị hỏng theo kiểu đó: giữ nguyên
            continue
        n_changed += new != line
        fixed.append(new)
    return "".join(fixed), n_changed


def loads_ok(text: str) -> bool:
    try:
        return isinstance(yaml.safe_load(text), dict)
    except yaml.YAMLError:
        return False


def main() -> int:
    if not TARGET.exists():
        print("Không thấy", TARGET)
        return 2
    raw = TARGET.read_bytes()
    text = raw.decode("utf-8-sig", errors="replace")
    if loads_ok(text):
        print(TARGET.name, "đọc được bình thường, không cần sửa.")
        return 0
    for enc in ("cp1258", "cp1252"):
        cand, n = fix_text(text, enc)
        if n and loads_ok(cand):
            shutil.copyfile(TARGET, TARGET.with_suffix(TARGET.suffix + ".mojibake.bak"))
            TARGET.write_text(cand, encoding="utf-8", newline="")
            print(f"Đã sửa {TARGET} ({n} dòng, đảo bảng mã {enc}). Bản gốc: {TARGET.name}.mojibake.bak")
            return 0
    print("KHÔNG tự sửa được (file hỏng theo kiểu khác hoặc sai cú pháp YAML). Khôi phục từ git:\n"
          f"  git log --oneline -- {TARGET.relative_to(ROOT) if TARGET.is_relative_to(ROOT) else TARGET}\n"
          f"  git checkout <commit_còn_tốt> -- <file>")
    return 1


if __name__ == "__main__":
    sys.exit(main())
