import os
import json
import logging
from datetime import datetime
from typing import List, Dict, Any, Optional

from pentrex.config.settings import REPORTS_DIR

logger = logging.getLogger("PenTrex")


class ReportManager:
    def __init__(self, reports_dir: str = REPORTS_DIR):
        self.reports_dir = reports_dir
        os.makedirs(self.reports_dir, mode=0o755, exist_ok=True)

    def list_reports(self) -> List[Dict]:
        reports = []
        if not os.path.exists(self.reports_dir):
            return reports
        for f in sorted(os.listdir(self.reports_dir)):
            fpath = os.path.join(self.reports_dir, f)
            reports.append({
                "id": f,
                "path": fpath,
                "size": os.path.getsize(fpath),
                "modified": datetime.fromtimestamp(os.path.getmtime(fpath)).isoformat(),
            })
        return reports

    def save_json(self, data: Any, filename: str) -> str:
        filepath = os.path.join(self.reports_dir, filename)
        with open(filepath, "w") as f:
            json.dump(data, f, indent=2)
        return filepath

    def get_report(self, report_id: str) -> Optional[str]:
        fpath = os.path.join(self.reports_dir, report_id)
        if os.path.exists(fpath):
            with open(fpath) as f:
                return f.read()
        return None
