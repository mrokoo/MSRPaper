# 待人工判读：pilot（2 条）

规则：看 cited 路径与候选文件，判断「任务要求的实现是否存在」。
判定码见 codebook.md v1.2（G1/G2/G4/G5/G6/G7/G8/G9 + E1–E4）。

## S0006 [exists] `chhuax/PrismTrace`  tree_n=222
- cited: `console/observer.rs`  (exact=?)
- task : - [x] 5.1 删除或收缩 `console/observer.rs` 中已迁移的扫描逻辑 || - 验证：sessions / requests / detail API 已迁移到 read model；`console/observer.rs` 仅保留 target/activity 兼容读链和待后续删除的旧 helper
- why  : bytes=-1，需人读
- cands: ['crates/prismtrace-host/src/console/observer.rs', 'crates/prismtrace-host/src/observer.rs', 'crates/prismtrace-host/src/claude_observer.rs', 'crates/prismtrace-host/src/codex_observer.rs']

```crates/prismtrace-host/src/console/observer.rs  (basename)
use super::{ConsoleActivityItem, ConsoleTargetFilterConfig, ConsoleTargetSummary};
use prismtrace_storage::StorageLayout;
use serde_json::Value;
use std::collections::BTreeMap;
use std::fs;
use std::io::{self, BufRead};
```

```crates/prismtrace-host/src/observer.rs  (basename)
pub use prismtrace_sources::{
    ObservedEvent, ObservedEventKind, ObserverChannelKind, ObserverHandshake, ObserverSession,
    ObserverSource, ObserverSourceFactory,
};
```

## S0011 [exists] `drosales10/OpenSpec`  tree_n=217
- cited: `agents-template.ts`  (exact=?)
- task : - [x] Rename `src/core/templates/readme-template.ts` to `agents-template.ts`
- why  : bytes=-1，需人读
- cands: ['src/core/templates/agents-template.ts']

```src/core/templates/agents-template.ts  (basename)
export const agentsTemplate = `# OpenSpec Instructions

Instructions for AI coding assistants using OpenSpec for spec-driven development.

## TL;DR Quick Checklist

```

