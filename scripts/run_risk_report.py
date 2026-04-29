from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend.app.services.report_service import ReportGenerationService  # noqa: E402


def main() -> None:
    service = ReportGenerationService()
    report = service.generate_report()
    print(f"[SUCCESS] 完成，已生成 {len(report.get('items', []))} 条风控报告。")


if __name__ == "__main__":
    main()
