"""env.py — xác định thư mục gốc dự án, nạp cấu hình đánh giá, ghi thông tin chạy."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import random
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np

ASSESS_DIR = Path(__file__).resolve().parents[1]          # ...\KLTN_AI_COACH\assessment
PROJECT_ROOT = ASSESS_DIR.parent                           # ...\KLTN_AI_COACH
CACHE_DIR = ASSESS_DIR / "_cache"
CONFIG_PATH = ASSESS_DIR / "config" / "assessment_config.yaml"
SPORT = "sprint_start"
SPORT_YAML = PROJECT_ROOT / "config" / "sport_configs" / f"{SPORT}.yaml"
SYSTEM_YAML = PROJECT_ROOT / "config" / "system_config.yaml"

EXIT_OK, EXIT_FAIL_CRITERIA, EXIT_NO_DATA = 0, 1, 3


def setup() -> Path:
    """Đưa gốc dự án vào sys.path và chdir về gốc (dự án dùng đường dẫn tương đối)."""
    for p in (str(PROJECT_ROOT), str(ASSESS_DIR)):
        if p not in sys.path:
            sys.path.insert(0, p)
    os.chdir(PROJECT_ROOT)
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    return PROJECT_ROOT


def load_config() -> Dict[str, Any]:
    import yaml
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def cfg_get(cfg: Dict[str, Any], dotted: str, default: Any = None) -> Any:
    cur: Any = cfg
    for part in dotted.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def set_seed(seed: int) -> np.random.Generator:
    random.seed(seed)
    np.random.seed(seed)
    return np.random.default_rng(seed)


def md5_of(path: Path) -> Optional[str]:
    try:
        return hashlib.md5(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def git_info() -> Dict[str, Any]:
    def _run(*a):
        try:
            return subprocess.run(["git", *a], cwd=PROJECT_ROOT, capture_output=True, text=True,
                                  timeout=10).stdout.strip()
        except Exception:  # noqa: BLE001
            return ""
    return {"commit": _run("rev-parse", "--short", "HEAD") or None,
            "dirty": bool(_run("status", "--porcelain")),
            "tag": _run("describe", "--tags", "--abbrev=0") or None}


def lib_versions() -> Dict[str, str]:
    out = {"python": platform.python_version(), "numpy": np.__version__}
    for mod in ("pandas", "scipy", "cv2", "onnxruntime", "ultralytics", "matplotlib", "yaml"):
        try:
            m = __import__(mod)
            out[mod] = getattr(m, "__version__", "?")
        except Exception:  # noqa: BLE001
            pass
    return out


def run_info(item: str, seed: int, extra: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    info = {
        "item": item, "seed": seed, "started_at": datetime.now().isoformat(timespec="seconds"),
        "yaml_sport_md5": md5_of(SPORT_YAML), "yaml_system_md5": md5_of(SYSTEM_YAML),
        "assessment_config_md5": md5_of(CONFIG_PATH), "git": git_info(), "versions": lib_versions(),
        "platform": platform.platform(),
    }
    if extra:
        info.update(extra)
    return info


def out_dir(group_dir: Path, item: str) -> Path:
    d = Path(group_dir) / "output" / item
    d.mkdir(parents=True, exist_ok=True)
    return d


def json_safe(o: Any) -> Any:
    if isinstance(o, dict):
        return {str(k): json_safe(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)):
        return [json_safe(v) for v in o]
    if isinstance(o, (np.bool_, bool)):
        return bool(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, (np.floating, float)):
        f = float(o)
        return f if np.isfinite(f) else None
    if isinstance(o, np.ndarray):
        return json_safe(o.tolist())
    if isinstance(o, Path):
        return str(o)
    return o


def write_json(path: Path, obj: Any) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(json_safe(obj), ensure_ascii=False, indent=2), encoding="utf-8")


def apply_sport_yaml(path) -> None:
    """Đánh giá một phiên bản YAML KHÁC (vd V3.1) mà KHÔNG sửa/đè file gốc: sao chép sang _cache và
    trỏ Pipeline tới bản sao. Gọi trước khi tạo Pipeline. Cache kết quả tách riêng theo md5 YAML."""
    global SPORT_YAML, SYSTEM_YAML
    if not path:
        return
    import shutil
    import yaml
    src = Path(path)
    if not src.is_absolute():
        src = PROJECT_ROOT / src
    if not src.exists():
        raise FileNotFoundError(f"--sport-yaml không tồn tại: {src}")
    tag = (md5_of(src) or "x")[:8]
    d = CACHE_DIR / "alt_config" / tag / "sport_configs"
    d.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, d / f"{SPORT}.yaml")
    sysc = yaml.safe_load(open(PROJECT_ROOT / "config" / "system_config.yaml", encoding="utf-8"))
    sysc["sport_config_dir"] = str(d)
    new_sys = d.parent / "system_config.yaml"
    new_sys.write_text(yaml.safe_dump(sysc, allow_unicode=True), encoding="utf-8")
    SPORT_YAML, SYSTEM_YAML = d / f"{SPORT}.yaml", new_sys
    try:
        from . import scoring
        scoring._PIPE = None
        scoring._SCORERS.clear()
    except Exception:  # noqa: BLE001
        pass
    print(f"[env] Dùng YAML thay thế: {src.name} (md5 {tag}) — file gốc KHÔNG bị sửa")


def yaml_version_header(path: Path, n: int = 3) -> str:
    try:
        lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
        return " ".join(l.lstrip("# ").strip() for l in lines[:n] if l.strip())[:200]
    except OSError:
        return ""
