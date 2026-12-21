# -*- coding: utf-8 -*-
"""写入 paper 抽样中需人读的 107 条判定（agent 依 DIGEST.md 逐条判读）。

判定依据见 codebook.md v1.2；每条理由见 ai_note。
注意：这是**单一编码者 + 规则引擎**的结果，没有双编码 κ，论文里必须如实声明。
"""
import os

import pandas as pd

import common as C

# (sample_id, code, note)
MANUAL = [
    # ---------- exists 桶：33 条，全部在附近路径找到真实实现 ----------
    ("P0001", "E1", "packages/backend/test/nonce.e2e-spec.ts 真实存在"),
    ("P0002", "E1", "ui/src/lib/components/FlockCanvas.svelte 真实存在"),
    ("P0003", "E1", "safe_fetch/_safe_markdown.py 真实存在"),
    ("P0007", "E1", "src/llm/client.ts 存在，83B 为接口定义本身"),
    ("P0010", "E1", "vitest.config.ts 存在（266B 配置）"),
    ("P0015", "E1", "sql_debug_logger.py 存在（742B）"),
    ("P0016", "E1", "WebGLScene.vue 在 src/components/layout/ 下"),
    ("P0018", "E1", "tracknet/utils/config.py 等真实存在"),
    ("P0019", "E1", "src/db/migrations/001_users.sql 真实存在"),
    ("P0024", "E1", "skills/distance-route/scripts/distance-route.sh 真实存在"),
    ("P0026", "E1", "src/EmmzLive/Program.cs 真实存在"),
    ("P0028", "E1", "spool-core/src/exif.rs 真实存在（迁移后位置）"),
    ("P0029", "E1", "生成产物 FileResponse.cs 与其模板均存在"),
    ("P0032", "E1", "packages/ecl-core/src/test/formatter.test.ts 存在"),
    ("P0033", "E1", "edit-view.tsx 在 packages/cli/src/tui/views/edit/ 下"),
    ("P0041", "E1", "src/lib/server/media-server/plex-auth-parse.ts 存在"),
    ("P0042", "E1", "examples/plugins/*/matcher.js 存在"),
    ("P0045", "E1", "backend/src/worker.ts 存在"),
    ("P0048", "E1", "frontend/src/components/SyncSettings.tsx 存在"),
    ("P0050", "E1", "src/core/envelope.ts 存在"),
    ("P0051", "E1", "src/main/java/.../AnchorConfiguration.java 存在"),
    ("P0056", "E1", "src/web/App.tsx 存在"),
    ("P0057", "E1", "src/content/config.ts 存在（547B）"),
    ("P0058", "E1", "src/app/soul/[roomId]/page.tsx 存在"),
    ("P0063", "E1", "src/main.ts 存在"),
    ("P0064", "E1", "app/Views/layouts/layout.php 存在"),
    ("P0067", "E1", "TileExecutors.java 存在（567B）"),
    ("P0068", "E1", "src/FanControlRuntime/FanWriter.swift 存在"),
    ("P0070", "E1", "apps/apis/src/app.ts 存在"),
    ("P0072", "E1", "src/hooks/useCategories.tsx 存在"),
    ("P0073", "E1", "apps/web/src/hooks/use-apartment-mutations.ts 存在"),
    ("P0076", "E1", "src/main/java/com/agentoffice/config/PluginConfig.java 存在"),
    ("P0078", "E1", "client/packages/api-sdk/src/apis/index.ts 等存在"),

    # ---------- ghost 桶：74 条 ----------
    ("P0087", "G1", "候选 bin/notion-sync/types.ts 与本任务无关"),
    ("P0090", "G5", "引用的是 URL 路径 /swagger-ui.html，不是仓库文件"),
    ("P0097", "G1", "候选只有 openspec 的 yaml/md，无 team.config.ts"),
    ("P0103", "G8", "任务是 Replace load-asdf.sh 为 mise 加载器，该文件应被移除"),
    ("P0111", "G8", "任务原文明确 Delete ceo/router.py 等"),
    ("P0112", "G5", "/opt/watchtower/run.sh 是部署目标路径，非仓库路径"),
    ("P0120", "G1", "候选为其他测试文件，无 test_multicore_ingestion.py"),
    ("P0124", "G8", "任务原文 Eliminar（西语删除）test_server.py 等孤儿文件"),
    ("P0127", "G1", "候选只有 openspec 文档，无 validator.bench.ts"),
    ("P0135", "G2", "sidebar.js 已改为 sidebar.ts，实现存在"),
    ("P0143", "G2", "ralph_opencode.sh 被 .mjs 版本取代，实现存在"),
    ("P0164", "G1", "候选为后端路由与 api 客户端，无 apps/web/src/App.tsx"),
    ("P0166", "G8", "任务要求删除所有 jsx 与旧 main.jsx"),
    ("P0168", "G5", "dist-gateway/gateway.js 是构建产物，源码 gateway/server.ts 存在"),
    ("P0169", "G8", "任务把 check-openspec-template.sh 的逻辑迁到 tests/*/test.sh"),
    ("P0170", "G5", "任务是往 .gitignore 加 doom.js，属生成物"),
    ("P0172", "G1", "候选只有 design.md，无 tokens.css"),
    ("P0175", "G5", "任务是从给定 URL 阅读文件，不是在本仓创建"),
    ("P0177", "G1", "候选为其他模块的 schemas.py，无 pedidos 下该文件"),
    ("P0178", "G8", "任务要求复制后 Hapus（删除）auto_configure.py"),
    ("P0179", "G1", "候选为 pdf_export handler，无 test_reanalyse_handler.py"),
    ("P0183", "G8", "任务原文被划掉并注明 reverted，文件本就不应存在"),
    ("P0190", "G1", "候选是 Rust 示例与集成测试，无 examples/single_arm.py"),
    ("P0194", "G2", "App.tsx 被 App.jsx 取代，路由配置在 jsx 中"),
    ("P0214", "G1", "候选只有 tests/test_statistics.py，无统计模块本体"),
    ("P0215", "G5", "skills.sh 是站点/约定名，不是仓库内路径"),
    ("P0218", "G5", "dist/core/... 是 goreleaser 产物，配置存在"),
    ("P0225", "G2", "任务实质改 internal/server/router.go，该文件存在"),
    ("P0230", "G2", "theme-palette.ts 存在，测试文件改名"),
    ("P0233", "G5", "driver.css 是 Driver.js 第三方库样式"),
    ("P0238", "G1", "候选 AdoExceptions.cs 与 BudgetExceededException 无关"),
    ("P0241", "G2", "端口目标是 src/services/dedup_service.py，该文件存在"),
    ("P0246", "G1", "候选为 e2e mock，无 frontend/src/services/api.ts"),
    ("P0251", "G2", "任务实质产出 docs/observability.md，该文件存在"),
    ("P0252", "G8", "任务说明 otel_setup.py replaces config.py"),
    ("P0260", "G1", "候选无 notify.go / share.go，无法确认实现"),
    ("P0262", "G5", "format.html 是模板格式名，不是文件路径"),
    ("P0263", "G1", "候选为登录页面与测试，无 middleware.ts"),
    ("P0264", "G5", "leaflet/dist/leaflet.css 是 node_modules 依赖路径"),
    ("P0266", "G2", "sync.js 已转成 sync.ts，实现存在"),
    ("P0268", "G2", "仓库内以 OpenKey（无扩展）形式存在"),
    ("P0272", "G1", "候选只有 CI 配置，无 lib/google-maps/loader.ts"),
    ("P0275", "G1", "候选为 dashboard 的 atoms，无 mcp_auth_cache.py"),
    ("P0276", "G2", "run() 实现在 agent/run.py，非 loop.py"),
    ("P0278", "G2", "任务原文指向 registry.js::loadBackend，非 backends.js"),
    ("P0279", "G2", "任务允许写在 tests/test_ai.py，该文件存在"),
    ("P0280", "G1", "候选只有 auth-spec.html 模板，无 user-management-spec.html"),
    ("P0287", "G2", "Scenario 以 Kotlin 注解形式存在（Scenario.kt）"),
    ("P0288", "G5", "main.js 是 esbuild 产物，src/main.ts 存在"),
    ("P0294", "G2", "仓库明确不用 .sql 文件，迁移写在 Rust 代码里"),
    ("P0296", "G8", "任务原文要求刪除 useGeneratePDF.test.ts"),
    ("P0313", "G5", "runtime-env.d.ts 是生成物，任务只改 .gitignore"),
    ("P0326", "G2", "lib.rs 不存在（bin crate），任务允许写在 main.rs，已实现"),
    ("P0329", "G1", "候选只有 test_cli.py，无 test_config.py"),
    ("P0349", "G2", "已移植为 rough-kotlin 下多个 Kotlin 文件"),
    ("P0361", "G2", "任务实质产出 observability-local.md，该文件存在"),
    ("P0364", "G5", "index.html 只是文案里的例子，不是本任务的目标文件"),
    ("P0366", "G5", "whisper.cpp 是上游依赖名，不是本仓路径"),
    ("P0373", "G5", "任务是去读上游 pi-tui 的文件，不在本仓"),
    ("P0385", "G5", "Reveal.js 是 CDN 库名，不是文件"),
    ("P0403", "G8", "任务本身允许 tailwind.config.ts 不存在，另用 vite.config.ts"),
    ("P0406", "G2", "类已实现为 ContextEnrichmentService.java（无 Default 前缀）"),
    ("P0408", "G5", "dist/404.html 是构建产物，源文件 src/pages/404.astro 存在"),
    ("P0410", "G5", "exports/rpc.ts 是生成产物，生成器 scripts/generate-rpc.ts 存在"),
    ("P0412", "G2", "auth.js 实为 src/auth.ts，实现存在"),
    ("P0435", "G2", "引用被截断，实为 types/export-flow.ts，该文件存在"),
    ("P0438", "G1", "候选只有 openspec 规格，无 distributed/producer.py"),
    ("P0452", "G2", "已改为 server/src/utils/pdfGenerator.ts"),
    ("P0453", "G5", "YYYYMMDDHHMMSS_<description>.sql 是命名约定占位符"),
    ("P0455", "G8", "任务要求 Eliminar（删除）src/script.js"),
    ("P0463", "G5", "Fuse.js 是库名，不是文件"),
    ("P0465", "G8", "任务明确要求不要重新引入 index.html"),
    ("P0468", "G2", "任务允许写在 Login.cshtml.cs 里，该文件存在"),
    ("P0480", "G5", "skills.sh 是外部站点，不是仓库路径"),
]


def main() -> None:
    os.makedirs(C.ANN, exist_ok=True)
    df = pd.DataFrame(MANUAL, columns=["sample_id", "final_code", "ai_note"])
    p = os.path.join(C.ANN, "verdicts_paper_manual.csv")
    df.to_csv(p, index=False, encoding="utf-8-sig")
    print(f"wrote {len(df)} -> {p}")
    print(df.final_code.value_counts().to_string())


if __name__ == "__main__":
    main()
