from __future__ import annotations

import argparse
import re
from pathlib import Path


FORBIDDEN_PATTERNS = {
    "management_only": r"管理层现在应做什么",
    "public_info_disclaimer": r"(公开资料无法确认|未能从公开资料确认)",
    "copying_language": r"不应照抄",
    "unsupported_manufacturing_priority": r"制造是标准最清晰",
    "minimum_loop": r"最小闭环",
    "ceremonial_36_month_plan": r"36\s*个月工作安排",
    "task_archive": r"任务档案",
    "verifiable_task_jargon": r"可验证任务",
    "old_draft_review": r"(?m)^#{1,4}\s+.*旧稿复盘",
    "research_method_section": r"(?m)^#{1,4}\s+.*研究方法",
    "unfinished_section": r"(?m)^#{1,4}\s+.*待完善事项",
    "source_process_narration": r"(公开资料|公开材料)(显示|表明|只能证明)",
    "evidence_boundary_filler": r"具体效果仍以项目验收为准",
    "visible_writing_scaffold": r"(?m)^#{1,4}\s*(结论前置|价值拔高|流程拆解|增量展示|未来规划)\s*$",
}


def collect_reference_definitions(text: str) -> set[int]:
    return {
        int(match.group(1))
        for match in re.finditer(r"(?m)^\[(\d+)\]\s+", text)
    }


def collect_reference_uses(body: str) -> set[int]:
    used: set[int] = set()
    for match in re.finditer(r"\[(\d+)\](?:\s*[-–]\s*\[(\d+)\])?", body):
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) else start
        used.update(range(start, end + 1))
    for match in re.finditer(r"\[(\d+)\s*[-–]\s*(\d+)\]", body):
        used.update(range(int(match.group(1)), int(match.group(2)) + 1))
    return used


def audit(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8")
    issues: list[str] = []

    reference_marker = re.search(
        r"(?m)^##\s+(参考文献|核心论文、标准与资料|资料来源)\s*$",
        text,
    )
    body = text[: reference_marker.start()] if reference_marker else text
    definitions = collect_reference_definitions(text)
    uses = collect_reference_uses(body)

    if definitions:
        expected = set(range(min(definitions), max(definitions) + 1))
        missing = sorted(expected - definitions)
        unused = sorted(definitions - uses)
        undefined = sorted(uses - definitions)
        if missing:
            issues.append(f"Missing reference definitions: {missing}")
        if unused:
            issues.append(f"Defined but unused references: {unused}")
        if undefined:
            issues.append(f"Used but undefined references: {undefined}")

    lines = text.splitlines()
    for index, line in enumerate(lines):
        if re.match(r"^###\s+", line):
            cursor = index + 1
            while cursor < len(lines) and not lines[cursor].strip():
                cursor += 1
            if cursor >= len(lines) or not re.match(r"^\*\*.+\*\*", lines[cursor].strip()):
                issues.append(
                    f"Subsection at line {index + 1} lacks a bold answer-first lead"
                )

    for index, line in enumerate(lines):
        stripped = line.strip()
        if (
            stripped.startswith("**")
            and stripped.endswith("**")
            and len(stripped) > 180
        ):
            issues.append(
                f"Overlong fully bold paragraph at line {index + 1}"
            )

    for label, pattern in FORBIDDEN_PATTERNS.items():
        for match in re.finditer(pattern, text):
            line = text.count("\n", 0, match.start()) + 1
            issues.append(f"{label} at line {line}: {match.group(0)}")

    return issues


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Audit a numeric-citation Chinese research Markdown draft."
    )
    parser.add_argument("path", type=Path)
    args = parser.parse_args()

    issues = audit(args.path)
    if issues:
        print(f"FAIL: {len(issues)} issue(s)")
        for issue in issues:
            print(f"- {issue}")
        return 1

    print(
        "PASS: citations, bold subsection leads, emphasis length, "
        "and prohibited-language checks"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
