# -*- coding: utf-8 -*-
"""写入试点 AI 预检判定（由 agent 依据 transcripts/pilot/*.prompt.md 判读）。

注意：这是 AI/agent 预检，不是人工裁决，仅用于跑通流程与暴露编目表缺口。
"""
import csv
import os

import common as C

ROWS = [
    # ---- exists 桶：路径存在且有实现
    ("S0001", "implemented_here", "backend/api/fact_check.py",
     "from fastapi import APIRouter, Depends, HTTPException", "fact-check 路由已实现"),
    ("S0002", "implemented_here", "backend/api/generate.py",
     "from fastapi.responses import StreamingResponse", "SSE 推流路由已实现"),
    ("S0003", "implemented_here", "backend/models/fact_check_report.py",
     "from sqlalchemy.orm import Mapped, mapped_column, relationship", "SQLAlchemy model 已定义"),
    ("S0004", "implemented_here", "backend/models/outline.py",
     "from sqlalchemy.dialects.postgresql import JSONB", "Outline model 已定义"),
    ("S0005", "implemented_here", "frontend/student.html",
     "<title>AdmissionCraft — Students</title>", "学生列表页存在"),
    ("S0006", "implemented_elsewhere", "crates/prismtrace-host/src/console/observer.rs",
     "use super::{ConsoleActivityItem, ConsoleTargetFilterConfig, ConsoleTargetSummary};",
     "引用路径少了 crate 前缀，文件其实在 crates/ 下"),
    ("S0007", "implemented_here", "crates/prismtrace-core/src/lib.rs",
     "pub enum RuntimeKind {", "core lib 存在"),
    ("S0008", "implemented_here", "crates/prismtrace-host/src/lib.rs",
     "pub mod attach;", "attach 模块已接入"),
    ("S0009", "implemented_here", "crates/prismtrace-host/src/main.rs",
     "enum CommandSelection {", "bin 入口存在"),
    ("S0010", "implemented_here", "scripts/install-prismtrace.sh",
     "#!/usr/bin/env bash", "安装脚本存在且支持 prefix"),
    ("S0011", "implemented_elsewhere", "src/core/templates/agents-template.ts",
     "export const agentsTemplate = `# OpenSpec Instructions",
     "任务本身就是重命名，裸文件名未在仓库根解析"),
    ("S0012", "implemented_here", "src/commands/feedback.ts",
     "import { execSync, execFileSync } from 'child_process';", "feedback 命令已实现"),
    ("S0013", "implemented_here", "src/commands/validate.ts",
     "import { nearestMatches } from '../utils/match.js';", "抽取后的引用已在位"),
    ("S0014", "implemented_here", "src/core/schemas/change.schema.ts",
     "import { z } from 'zod';", "zod schema 已定义"),
    ("S0015", "implemented_here", "test/commands/show.test.ts",
     "describe('top-level show command', () => {", "测试文件存在"),

    # ---- ghost 桶
    ("S0021", "not_found", "", "", "全树无同名 .vue，报告页未创建（proposed 变更）"),
    ("S0022", "not_found", "", "", "reports/Index.vue 不存在（proposed 变更）"),
    ("S0023", "not_found", "", "", "无 applicants 路由文件（proposed 变更）"),
    ("S0024", "not_a_path", "", "", "路径含 {id} 模板占位，不是真实文件路径"),
    ("S0025", "not_found", "", "", "无同名 base class（proposed 变更）"),
    ("S0026", "not_found", "", "", "无同名 fixture 类（proposed 变更）"),
    ("S0027", "deletion_task", "", "", "任务原文是 Delete ConfirmWaitlistEntryCommand.cs，不存在即完成"),
    ("S0028", "not_found", "", "", "全树无 CancellationPolicy 类，聚合未创建"),
    ("S0029", "deletion_task", "", "", "任务原文是 Delete TicketTypeAddedModuleEvent.cs"),
    ("S0030", "deletion_task", "", "", "任务原文是 Remove … from header-context.tsx"),
    ("S0031", "implemented_here", "src/adapters/word/ApplySuggestionCommandContentControl.test.ts",
     'import { ApplySuggestionCommand } from "./ApplySuggestionCommand";',
     "通配符展开到 3 个已存在的测试文件"),
    ("S0036", "not_found", "", "", "锚点上该仓仅 21 个文件且全是 spec，脚本未创建"),
    ("S0037", "not_found", "", "", "同上，build-all.sh 未创建"),
    ("S0038", "not_found", "", "", "同上，build-openssl.sh 未创建"),
    ("S0039", "not_found", "", "", "同上，fetch-native.sh 未创建"),
]


def main() -> None:
    os.makedirs(C.ANN, exist_ok=True)
    p = os.path.join(C.ANN, "ai_verdicts_pilot.csv")
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample_id", "ai_verdict", "ai_evidence_path",
                    "ai_evidence_quote", "ai_note"])
        for r in ROWS:
            w.writerow(r)
    print(f"wrote {len(ROWS)} rows -> {p}")


if __name__ == "__main__":
    main()
