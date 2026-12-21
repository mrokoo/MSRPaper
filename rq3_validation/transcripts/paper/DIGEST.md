# 待人工判读：paper（107 条）

规则：看 cited 路径与候选文件，判断「任务要求的实现是否存在」。
判定码见 codebook.md v1.2（G1/G2/G4/G5/G6/G7/G8/G9 + E1–E4）。

## P0001 [exists] `BigtoC/mantraUSD-Pay`
- cited: `nonce.e2e-spec.ts`
- task : - [x] 4.6 Write e2e tests for nonce endpoint (nonce.e2e-spec.ts - 15 tests passing)
- why  : bytes=-1，需人读 | cands=['packages/backend/test/nonce.e2e-spec.ts']
```packages/backend/test/nonce.e2e-spec.ts (basename)
import { Test, TestingModule } from '@nestjs/testing';
import { ValidationPipe } from '@nestjs/common';
import * as request from 'supertest';
import {
  FastifyAdapter,
```

## P0002 [exists] `C360Studio/semboids`
- cited: `FlockCanvas.svelte`
- task : - [x] 4.4 `FlockCanvas.svelte`: rAF loop, velocity-oriented triangles, DPR
- why  : bytes=-1，需人读 | cands=['ui/src/lib/components/FlockCanvas.svelte']
```ui/src/lib/components/FlockCanvas.svelte (basename)
<script lang="ts">
  import type { FlockConnection } from "$lib/stores/flock.svelte";

  let { conn }: { conn: FlockConnection } = $props();

```

## P0003 [exists] `CashWilliams/safe-fetch`
- cited: `_safe_markdown.py`
- task : - [x] 4.1 Implement reference-link resolution in `_safe_markdown.py` per design D2: parse definitions, rewrite full and collapsed reference usages to inline form (unresol
- why  : bytes=-1，需人读 | cands=['safe_fetch/_safe_markdown.py', 'tests/test_safe_markdown.py']
```safe_fetch/_safe_markdown.py (basename)
"""Safe Markdown transformation for LLM-ready output."""
from __future__ import annotations

import re

```

## P0007 [exists] `Derek-Ashmore/book-generator-ai-agent`
- cited: `src/llm/client.ts`
- task : - [x] 5.1 Create `src/llm/client.ts` defining the `LlmClient` interface with `generateSection(prompt: string): Promise<string>`
- why  : bytes=83，需人读 | cands=[]

## P0010 [exists] `HerbertGao/subway-lcd-monitor`
- cited: `vitest.config.ts`
- task : - [x] 2.2 创建 `vitest.config.ts`：`node` 测试环境，复用 `@/*` 路径别名，按 `src/core/**/*.test.ts` 发现测试
- why  : bytes=266，需人读 | cands=[]

## P0015 [exists] `Mark1002/vanna-ai-practice`
- cited: `sql_debug_logger.py`
- task : - [x] 1.1 Create `sql_debug_logger.py` next to `main.py`.
- why  : bytes=742，需人读 | cands=[]

## P0016 [exists] `Maurice-H/Website`
- cited: `WebGLScene.vue`
- task : - [x] 6.3 [W1] Move the resize listener from `WebGLScene.vue` to the centralized `useViewportStore` (per project-bridge rule 19).
- why  : bytes=-1，需人读 | cands=['src/components/layout/WebGLScene.vue', 'src/composables/__tests__/useViewportStore.spec.ts', 'src/composables/useViewportStore.ts']
```src/components/layout/WebGLScene.vue (basename)
<template>
  <TresPerspectiveCamera :position="[0, 0, 5]" :look-at="[0, 0, 0]" />

  <!-- Indoor Dust Motes -->
  <TresPoints ref="dustRef">
```

## P0018 [exists] `Motoki0705/tracknet`
- cited: `config.py`
- task : - [x] Add configuration dataclasses in `config.py`
- why  : bytes=-1，需人读 | cands=['tracknet/models/lora/config.py', 'tracknet/utils/config.py', 'docs/config/config.md']
```tracknet/models/lora/config.py (basename)
"""Configuration dataclasses for LoRA and quantization.

This module defines the configuration classes used to control
LoRA and quantization behavior in TrackNet models.
"""
```

## P0019 [exists] `Proskynete/color-contrast-checker`
- cited: `001_users.sql`
- task : - [x] 3.3 Create migration `001_users.sql` — `users` table
- why  : bytes=-1，需人读 | cands=['src/db/migrations/001_users.sql', 'src/db/migrations/006_users_stripe.sql', 'src/db/migrations/007_users_lemonsqueezy.sql']
```src/db/migrations/001_users.sql (basename)
CREATE TABLE IF NOT EXISTS users (
  id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  clerk_id            TEXT UNIQUE NOT NULL,
  email               TEXT NOT NULL,
  plan                TEXT NOT NULL DEFAULT 'free' CHECK (plan IN ('free', 'pro', 'teams')),
```

## P0024 [exists] `StephanGeorg/distance.tools-skills`
- cited: `scripts/distance-route.sh`
- task : - [x] 2.1 Create scripts/distance-route.sh bash script
- why  : bytes=-1，需人读 | cands=['skills/distance-route/scripts/distance-route.sh']
```skills/distance-route/scripts/distance-route.sh (basename)
#!/usr/bin/env bash

# Distance Route Skill - Main Script
# Calulates distances between locations using distance.tools API

```

## P0026 [exists] `ThatRendle/emmz.live`
- cited: `Program.cs`
- task : - [x] 2.5 Wire `Database.MigrateAsync()` in `Program.cs` to auto-migrate on startup || - [x] 3.3 Log configured slugs at Information level in `Program.cs`
- why  : bytes=-1，需人读 | cands=['src/EmmzLive/Program.cs']
```src/EmmzLive/Program.cs (basename)
using EmmzLive.Auth;
using EmmzLive.Configuration;
using EmmzLive.Data;
using EmmzLive.Filters;
using EmmzLive.Infrastructure;
```

## P0028 [exists] `WanliSha/Spool`
- cited: `exif.rs`
- task : - [x] 1.2 Move core metadata logic (`metadata.rs`, `exif.rs`, `xmp.rs`, `iptc.rs`, and supporting modules `decode.rs`, `lib.rs` helpers) into `spool-core` crate, removing
- why  : bytes=-1，需人读 | cands=['spool-core/src/exif.rs', 'src-tauri/src/exif.rs', 'spool-core/src/metadata.rs']
```spool-core/src/exif.rs (basename)
use little_exif::exif_tag::ExifTag;
use little_exif::metadata::Metadata;
use little_exif::rational::uR64;
use std::collections::HashMap;
use std::path::Path;
```

## P0029 [exists] `Webhooks-Ltd/ApiStitch`
- cited: `FileResponse.cs`
- task : - [x] 6.2 Conditionally emit `FileResponse.cs` when any operation has ContentKind.OctetStream response
- why  : bytes=-1，需人读 | cands=['samples/PetStore/PetStore.Client/Generated/FileResponse.cs', 'src/ApiStitch/Emission/Templates/FileResponse.sbn-cs']
```samples/PetStore/PetStore.Client/Generated/FileResponse.cs (basename)
#nullable enable
using System;
using System.CodeDom.Compiler;
using System.IO;
using System.Net.Http;
```

## P0032 [exists] `aehrc/ecl-lsp`
- cited: `server/src/test/formatter.test.ts`
- task : - [x] 8.1 Create server/src/test/formatter.test.ts
- why  : bytes=-1，需人读 | cands=['packages/ecl-core/src/test/formatter.test.ts']
```packages/ecl-core/src/test/formatter.test.ts (basename)
// Copyright 2026 Commonwealth Scientific and Industrial Research Organisation (CSIRO)
// ABN 41 687 119 230. SPDX-License-Identifier: Apache-2.0

import { test, describe } from 'node:test';
import assert from 'node:assert';
```

## P0033 [exists] `agent-facets/facets`
- cited: `edit-view.tsx`
- task : - [x] 3.2 Explore: Review `packages/cli/src/tui/views/create/create-view.tsx` and `packages/cli/src/tui/views/edit/edit-view.tsx`, recording both duplicated `computeFocus
- why  : bytes=-1，需人读 | cands=['packages/cli/src/tui/views/edit/edit-view.tsx', 'packages/cli/src/tui/views/create/create-view.tsx']
```packages/cli/src/tui/views/edit/edit-view.tsx (basename)
import { DEFAULT_VERSION, isValidKebabCase } from '@agent-facets/engine'
import { validateFacetName } from '@agent-facets/protocol'
import { Box, Text } from 'ink'
import { useCallback, useEffect } from 'react'
import { AssetSection } from '../../components/asset-section.tsx'
```

## P0041 [exists] `diegopeixoto/posterpilot`
- cited: `plex-auth-parse.ts`
- task : - [x] 4.2 Add `media-server/plex-auth.ts#listConnections(token, clientId)` (`GET plex.tv/api/v2/resources?includeHttps=1`) returning `{ serverName, uri, address, local, r
- why  : bytes=-1，需人读 | cands=['src/lib/server/media-server/plex-auth-parse.ts']
```src/lib/server/media-server/plex-auth-parse.ts (basename)
/**
 * Pure parsers for the plex.tv auth/discovery responses.
 *
 * No I/O or framework imports — unit-tested in isolation. The network client in
 * `plex-auth.ts` does the fetches and delegates shaping to these functions.
```

## P0042 [exists] `floatDreamWithSong/oh-my-select`
- cited: `matcher.js`
- task : - [x] 1.2 实现 `matcher.js` 的保守同步匹配逻辑。
- why  : bytes=-1，需人读 | cands=['examples/plugins/color-converter/matcher.js', 'examples/plugins/quick-search/matcher.js']
```examples/plugins/color-converter/matcher.js (basename)
export function match(context) {
  const selectedText =
    typeof context?.selectedText === "string" ? context.selectedText.trim() : ""

  return isSupportedColor(selectedText)
```

## P0045 [exists] `halans/Wcag-Inspector`
- cited: `backend/worker.ts`
- task : - [x] 2.1 Select a Worker-native framework (Hono, itty-router, or @cloudflare/express) and scaffold a new `backend/worker.ts` entry exposing `export default` with `fetch`
- why  : bytes=-1，需人读 | cands=['backend/src/worker.ts']
```backend/src/worker.ts (basename)
import { Hono } from "hono";
import { cors } from "hono/cors";
import type { ExecutionContext } from "@cloudflare/workers-types";
import type { ContentfulStatusCode } from "hono/utils/http-status";
import {
```

## P0048 [exists] `ilaziness/vexo`
- cited: `SyncSettings.tsx`
- task : - [x] 2.1 Limit version list to display only first 10 versions in SyncSettings.tsx || - [x] 2.2 Add delete icon button to each version item in SyncSettings.tsx
- why  : bytes=-1，需人读 | cands=['frontend/src/components/SyncSettings.tsx']
```frontend/src/components/SyncSettings.tsx (basename)
import React, { useState, useEffect } from "react";
import {
  Box,
  Typography,
  Paper,
```

## P0050 [exists] `jim80net/memex-hermes`
- cited: `envelope.ts`
- task : - [x] 3.1 After writing the file, compute `relative(syncRepoDir, filePath)` (single repo-relative path), call `commitAndMaybePush`; return `{written, committed: result.co
- why  : bytes=-1，需人读 | cands=['src/core/envelope.ts', 'memex_hermes/envelope.py']
```src/core/envelope.ts (basename)
// JSON envelope contract between the Python MemoryProvider and the memex-hermes
// binary. Single source of truth — the Python side (memex_hermes/envelope.py)
// mirrors these shapes as TypedDicts. Drift between the two is a contract bug.
//
// The base HookInput from memex-core carries hook_event_name + a few optional
```

## P0051 [exists] `jimador/arc-mem`
- cited: `AnchorConfiguration.java`
- task : - [x] 3.1 Delete `validateConfiguration()` method and `@PostConstruct` import from `AnchorConfiguration.java`
- why  : bytes=-1，需人读 | cands=['src/main/java/dev/dunnam/diceanchors/anchor/AnchorConfiguration.java']
```src/main/java/dev/dunnam/diceanchors/anchor/AnchorConfiguration.java (basename)
package dev.dunnam.diceanchors.anchor;

import dev.dunnam.diceanchors.DiceAnchorsProperties;
import dev.dunnam.diceanchors.assembly.RelevanceScorer;
import dev.dunnam.diceanchors.extract.CompositeDuplicateDetector;
```

## P0056 [exists] `lstudlo/Riverbank`
- cited: `App.tsx`
- task : - [x] 2.3 Connect animations to App.tsx state (showThrowAnimation, showReceiveAnimation) || - [x] 5.1 Wire up animation triggers from App.tsx throw/receive flow
- why  : bytes=-1，需人读 | cands=['src/web/App.tsx', 'src/web/App.css']
```src/web/App.tsx (basename)
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { River } from "@/components/River";
```

## P0057 [exists] `luiz-brasil/NexusNode`
- cited: `src/content/config.ts`
- task : - [x] 1.2 Configure the Astro content collection schema for `posts` in `src/content/config.ts` based on `openspec/data_schema.spec.yaml`
- why  : bytes=547，需人读 | cands=[]

## P0058 [exists] `luojinghui/neon`
- cited: `[roomId]/page.tsx`
- task : - [x] 2. 创建 `[roomId]/page.tsx` 页面骨架 — 三段式布局 + TopBar
- why  : bytes=-1，需人读 | cands=['src/app/cloud/page.tsx', 'src/app/page.tsx', 'src/app/soul/[roomId]/page.tsx']
```src/app/cloud/page.tsx (basename)
'use client';

import '@/styles/index.css';
import { App } from 'antd';
import { useEffect } from 'react';
```

## P0063 [exists] `mtymek/opencode-obsidian`
- cited: `main.ts`
- task : - [x] 5.1 Import `OpenCodeClient` and `WorkspaceContext` in main.ts
- why  : bytes=-1，需人读 | cands=['src/main.ts', 'main.js', 'src/OpenCodeClient.ts']
```src/main.ts (basename)
import { Plugin, WorkspaceLeaf, Notice, EventRef, MarkdownView } from "obsidian";
import { OpenCodeSettings, DEFAULT_SETTINGS, OPENCODE_VIEW_TYPE } from "./types";
import { OpenCodeView } from "./OpenCodeView";
import { OpenCodeSettingTab } from "./SettingsTab";
import { ProcessManager, ProcessState } from "./ProcessManager";
```

## P0064 [exists] `oli4202/edusync-mu`
- cited: `app/Views/layout.php`
- task : - [x] 7.1 Create `app/Views/layout.php` — shared layout with sidebar, header, footer (extracted from current sidebar.php)
- why  : bytes=-1，需人读 | cands=['app/Views/layouts/layout.php']
```app/Views/layouts/layout.php (basename)
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
```

## P0067 [exists] `slonikmak/trionix-map`
- cited: `src/main/java/com/trionix/maps/internal/concurrent/TileExecutors.java`
- task : - [x] 2.1 Update `TileExecutors` to use `Executors.newVirtualThreadPerTaskExecutor()` (or equivalent) and enforce Java 21 compilation. (implemented: `src/main/java/com/tr
- why  : bytes=567，需人读 | cands=[]

## P0068 [exists] `spdc-elm/open-macs-fan-control`
- cited: `FanWriter.swift`
- task : - [x] 1.2 Refactor `FanWriter.swift` request/response handling into a shared daemon protocol plus an unprivileged client that connects over local IPC
- why  : bytes=-1，需人读 | cands=['src/FanControlRuntime/FanWriter.swift']
```src/FanControlRuntime/FanWriter.swift (basename)
import Foundation

package protocol PrivilegedFanWriter {
    func inspectFans() throws -> [FanReading]
    func applyTarget(fanIndex: Int, rpm: Int) throws
```

## P0070 [exists] `thalesraymond/release-gamification`
- cited: `src/app.ts`
- task : - [x] 2.4 Create the Fastify application factory in `src/app.ts`
- why  : bytes=-1，需人读 | cands=['apps/apis/src/app.ts']
```apps/apis/src/app.ts (basename)
import fastify, { FastifyError, FastifyInstance } from "fastify";
import helmet from "@fastify/helmet";
import cors from "@fastify/cors";
import sensible from "@fastify/sensible";
import swagger from "@fastify/swagger";
```

## P0072 [exists] `thiagonmiziara/seara-finance`
- cited: `useCategories.tsx`
- task : - [x] 1.1 No handler de snapshot não-vazio em `useCategories.tsx`, fazer merge de `DEFAULT_CATEGORIES` com `cats` do Firestore via `Map<value, Category>` (defaults primei
- why  : bytes=-1，需人读 | cands=['src/hooks/useCategories.tsx', 'coverage/src/hooks/useCategories.tsx.html']
```src/hooks/useCategories.tsx (basename)
import {
  useEffect,
  useState,
  useCallback,
  createContext,
```

## P0073 [exists] `tommyle1310/vully`
- cited: `use-apartment-mutations.ts`
- task : - [x] 3.2 Split `use-apartments.ts` (355 lines) into `apartment.types.ts`, `use-apartment-queries.ts`, `use-apartment-mutations.ts`; barrel re-export from `use-apartments
- why  : bytes=-1，需人读 | cands=['apps/web/src/hooks/use-apartment-mutations.ts', 'apps/web/src/hooks/use-apartments.ts', 'apps/web/src/hooks/apartment.types.ts']
```apps/web/src/hooks/use-apartment-mutations.ts (basename)
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { apiClient } from '@/lib/api-client';
import {
  CreateApartmentInput,
  UpdateApartmentInput,
```

## P0076 [exists] `washcycle/minecraft-agent-office`
- cited: `PluginConfig.java`
- task : - [x] 5.3 Update `PluginConfig.java` to parse new floor geometry fields and sessions-file path
- why  : bytes=-1，需人读 | cands=['src/main/java/com/agentoffice/config/PluginConfig.java']
```src/main/java/com/agentoffice/config/PluginConfig.java (basename)
package com.agentoffice.config;

import com.agentoffice.AgentOfficePlugin;
import org.bukkit.configuration.file.FileConfiguration;

```

## P0078 [exists] `xykjlcx/meta-build`
- cited: `index.ts`
- task : - [x] 9.1 `pnpm generate:api-sdk` 生成 exam hooks（在 `试卷管理/` 文件夹，按 @Tag 中文名，同 notice 惯例）；**手动在 api-sdk index.ts barrel re-export** exam hooks + ExamVo 等类型（barrel 是显式具名导出非 wi
- why  : bytes=-1，需人读 | cands=['client/packages/api-sdk/src/apis/index.ts', 'client/packages/api-sdk/src/generated/models/index.ts', 'client/packages/api-sdk/src/index.ts']
```client/packages/api-sdk/src/apis/index.ts (basename)
export { authApi } from './auth-api';
export { fileApi } from './file-api';
export { menuApi } from './menu-api';
export {
  noticeApi,
```

## P0087 [ghost] `daodaoedu/daodao`
- cited: `admin-user.types.ts`
- task : - [x] 1.1 在 `src/types/` 新增 `admin-user.types.ts`，定義 AdminUserListResponse、AdminUserDetailResponse、AdminUserFilters 等類型
- why  : 有候选，需人读 | cands=['bin/notion-sync/types.ts']
```bin/notion-sync/types.ts (keyword)
import { z } from "zod";

export const TARGET_REPOS = [
  "daodao-server",
  "daodao-f2e",
```

## P0090 [ghost] `matBentes/manga-tracker`
- cited: `/swagger-ui.html`
- task : - [x] 1.2 Add springdoc paths to `backend/src/main/resources/application.properties` (`springdoc.swagger-ui.path=/swagger-ui.html`, `springdoc.api-docs.path=/v3/api-docs`
- why  : 有候选，需人读 | cands=['backend/src/main/resources/application.properties', 'backend/src/main/java/com/mangatracker/backend/security/SecurityConfig.java', 'backend/src/test/java/com/mangatracker/backend/security/SecurityConfigTest.java']
```backend/src/main/resources/application.properties (keyword)
# ── Server ──────────────────────────────────────────────────────────────────
server.port=8080

# ── Database ─────────────────────────────────────────────────────────────────
spring.datasource.url=${DB_URL:jdbc:postgresql://localhost:5432/manga_tracker}
```

## P0097 [ghost] `Myriad-Dreamin/meow-flow`
- cited: `team.config.ts`
- task : - [x] 1.2 Implement `team.config.ts` discovery plus `--config` override handling in `packages/meow-flow`. || - [x] 3.1 Update CLI help text and package-level documentatio
- why  : 有候选，需人读 | cands=['openspec/changes/archive/2026-04-23-bootstrap-meow-flow-packages/.openspec.yaml', 'openspec/changes/archive/2026-04-24-add-meow-flow-shared-config-install/.openspec.yaml', 'openspec/changes/archive/2026-04-24-add-meow-flow-shared-config-install/design.md']
```openspec/changes/archive/2026-04-23-bootstrap-meow-flow-packages/.openspec.yaml (keyword)
schema: spec-driven
created: 2026-04-22
```

## P0103 [ghost] `monlor/dotfiles`
- cited: `script/load-asdf.sh`
- task : - [x] 2.1 Replace `script/load-asdf.sh` with a shared loader that activates `mise` for interactive and non-interactive shells.
- why  : 有候选，需人读 | cands=['config/mise/config.toml', 'openspec/changes/archive/2026-05-21-migrate-asdf-to-mise/.openspec.yaml', 'openspec/changes/archive/2026-05-21-migrate-asdf-to-mise/design.md']
```config/mise/config.toml (keyword)
[tools]
go = "1.25.1"
python = "3.13.5"
node = "24.11.0"
bun = "1.3.2"
```

## P0111 [ghost] `akatzmann/headmesh`
- cited: `ceo/router.py`
- task : - [x] 1.1 Delete `ceo/agent.py`, `ceo/inbox.py`, `ceo/outbox.py`, `ceo/router.py`, `ceo/notify.py`, `ceo/todo.py`
- why  : 有候选，需人读 | cands=['tests/deprecated/test_unified_agent.py', 'tests/deprecated/test_no_outbox.py']
```tests/deprecated/test_unified_agent.py (keyword)
"""
Tests for the unified Agent class.
CEO, Department Head, and Worker are all Agent instances.
"""

```

## P0112 [ghost] `alan2000alex/droplet-config`
- cited: `/opt/watchtower/run.sh`
- task : - [x] 7.4 Add a `template` task to deploy `/opt/watchtower/run.sh` from `watchtower-run.sh.j2` with mode `0755`
- why  : 有候选，需人读 | cands=['ansible/roles/env/templates/workload-env.sh.j2', 'ansible/roles/ubuntu_base/templates/50unattended-upgrades.j2', 'ansible/roles/ubuntu_base/templates/apt-daily-timer-override.conf.j2']
```ansible/roles/env/templates/workload-env.sh.j2 (keyword)
#!/bin/sh
# Managed by Ansible — do not edit manually
{% for key, value in workload_env.items() %}
export {{ key }}="{{ value }}"
{% endfor %}
```

## P0120 [ghost] `handbrianc/secondbrain`
- cited: `test_multicore_ingestion.py`
- task : - [x] 8.1 Create test `test_multicore_ingestion.py` in `tests/test_document/`
- why  : 有候选，需人读 | cands=['tests/test_document/conftest.py', 'tests/test_document/test_chunking.py', 'tests/test_document/test_coverage_gaps.py']
```tests/test_document/conftest.py (keyword)
"""Pytest fixtures for document tests."""

import sys
import tempfile
from pathlib import Path
```

## P0124 [ghost] `m1ll444/PG_2526_Milagros_Llusca`
- cited: `test_server.py`
- task : - [x] 1.4 Eliminar archivos huérfanos de la raíz (`test_server.py`, `index.html`, `Schema.html`)
- why  : 有候选，需人读 | cands=['esp32/index.html', 'web_server/index.html', 'web_server/schema.html']
```esp32/index.html (keyword)
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
```

## P0127 [ghost] `myWsq/RavenJS`
- cited: `benchmark/micro/validator.bench.ts`
- task : - [x] 8.1 Update `benchmark/micro/validator.bench.ts` imports to use `@ravenjs/jtd-validator`
- why  : 有候选，需人读 | cands=['openspec/changes/archive/2026-02-20-extract-jtd-validator/.openspec.yaml', 'openspec/changes/archive/2026-02-20-extract-jtd-validator/design.md', 'openspec/changes/archive/2026-02-20-extract-jtd-validator/proposal.md']
```openspec/changes/archive/2026-02-20-extract-jtd-validator/.openspec.yaml (keyword)
schema: spec-driven
created: 2026-02-20
```

## P0135 [ghost] `tuliopc23/tulio-personal-website`
- cited: `sidebar.js`
- task : - [x] 1.6 Add swipe-to-close gesture support (handled by existing sidebar.js) || - [x] 1.8 Add focus trap when drawer is open (handled by existing sidebar.js)
- why  : 有候选，需人读 | cands=['src/scripts/sidebar.ts']
```src/scripts/sidebar.ts (stem)
(() => {
  const body = document.body;
  if (!body) {
    return;
  }
```

## P0143 [ghost] `AngDrew/openspec-vscode`
- cited: `ralph_opencode.sh`
- task : - [x] 4.1 Implement `ralph_opencode.mjs` script that mirrors `ralph_opencode.sh` behavior (attach, MAX_ITERS, task loop, verification)
- why  : 有候选，需人读 | cands=['ralph_opencode.mjs']
```ralph_opencode.mjs (stem)
#!/usr/bin/env node
// Cross-platform Node runner mirroring ralph_opencode.sh.

import * as fs from 'fs';
import * as path from 'path';
```

## P0164 [ghost] `Jouryjc/kb-server`
- cited: `apps/web/src/App.tsx`
- task : - [x] 7.3 在 `apps/web/src/App.tsx` 注册 `/console/model-endpoints` 路由与侧栏菜单项
- why  : 有候选，需人读 | cands=['apps/server/src/routes/model-endpoints.ts', 'apps/server/test/model-endpoints.test.ts', 'apps/web/src/api/model-endpoints.ts']
```apps/server/src/routes/model-endpoints.ts (keyword)
import { Router } from 'express';
import {
  CreateModelEndpointInput,
  isErr,
  KbError,
```

## P0166 [ghost] `Key0329/ai10-test-project`
- cited: `main.jsx`
- task : - [x] 1.3 更新 `index.html` 的 mount point 和 script entry（從 main.jsx 改為 main.js） || - [x] 7.1 刪除所有 React 相關檔案（*.jsx、舊 main.jsx）
- why  : 有候选，需人读 | cands=['backend/main.py', 'frontend/src/main.js', 'frontend/index.html']
```backend/main.py (stem)
"""Claude Remote Agent — FastAPI entry point."""

import asyncio
import logging
import os
```

## P0168 [ghost] `Lab271/PenPlotter`
- cited: `dist-gateway/gateway.js`
- task : - [x] 1.1 Add `esbuild` (dev dep) and a `build:gateway` script that bundles `gateway/server.ts` into `dist-gateway/gateway.js`, with `serialport` marked external and the 
- why  : 有候选，需人读 | cands=['gateway/server.ts']
```gateway/server.ts (keyword)
import { createServer } from 'node:http';
import { spawn } from 'node:child_process';
import { readFile, writeFile, rename } from 'node:fs/promises';
import { readFileSync, writeFileSync, renameSync, openSync, fsyncSync, closeSync } from 'node:fs';
import { dirname, extname, join, normalize } from 'node:path';
```

## P0169 [ghost] `Larusso/nix-flake-templates`
- cited: `check-openspec-template.sh`
- task : - [x] 1.1 Create `tests/<name>/test.sh` per template (e.g. `tests/openspec/test.sh`) — move or recreate the logic from the current `check-openspec-template.sh` so each te
- why  : 有候选，需人读 | cands=['tests/openspec/test.sh']
```tests/openspec/test.sh (keyword)
#!/usr/bin/env bash
# OpenSpec template: flake check + content tests.
# Run from repo root: ./tests/openspec/test.sh
# Optional: SKIP_CONTENT_TESTS=1 to only run flake check (faster).
set -euo pipefail
```

## P0170 [ghost] `MWest2020/can_nextcloud_run_doom`
- cited: `doom.js`
- task : - [x] 1.3 Add `public/wasm/doom.wasm` and `public/wasm/doom.js` to `.gitignore` || - [x] 3.2 Configure `window.Module` before loading `doom.js`: set `canvas`, `noInitialR
- why  : 有候选，需人读 | cands=['.gitignore']
```.gitignore (keyword)
# Node / JS build artifacts
node_modules/
js/node_modules/
dist/
js/dist/
```

## P0172 [ghost] `MyEducationalRepos/clase03-agent`
- cited: `tokens.css`
- task : - [x] 7.1 Scaffold React + Vite + Tailwind; add design tokens per `design.md` §8.5 (`tailwind.config.ts`, `tokens.css`)
- why  : 有候选，需人读 | cands=['openspec/changes/archive/2026-07-01-insurex-adk-claims-agent/design.md', 'openspec/changes/archive/2026-07-01-live-eval-persistence/design.md', 'openspec/changes/archive/2026-07-01-readme-eval-business-managers/design.md']
```openspec/changes/archive/2026-07-01-insurex-adk-claims-agent/design.md (keyword)
## Context

Grupo Insurex is a Chilean insurance broker offering six product lines (Todo Riesgo Construcción, Vehículo Liviano/Pesado, Incendio Comercial, Colectivo Salud y Vida, Responsabilidad Civil, Automóviles). Claims notification is regulated by the CMF and requires judgment that simple automation cannot provide.

This is a **greenfield teaching project** (`clase03-agent`) for students learning agent engineering. The system must be demonstrably agentic: multi-turn reasoning, tool selection, delegation to specialists, and adaptive clarification. Mock data only; no production integrations.
```

## P0175 [ghost] `Ogame3334/new_mypage`
- cited: `Header.module.css`
- task : - [x] Read `Header.tsx` and `Header.module.css` from the provided GitHub URLs.
- why  : 有候选，需人读 | cands=['src/stories/Header.tsx']
```src/stories/Header.tsx (keyword)
import { Button } from './Button';
import './header.css';

type User = {
  name: string;
```

## P0177 [ghost] `RussoLucas-Lab/FoodStore-SDD`
- cited: `backend/app/modules/pedidos/schemas_forma_pago.py`
- task : - [x] 2.5 Crear `backend/app/modules/pedidos/schemas_forma_pago.py` (o agregar a `schemas.py`) con `FormaPagoRead` (`codigo: str`, `descripcion: str | None`)
- why  : 有候选，需人读 | cands=['backend/app/modules/admin/schemas.py', 'backend/app/modules/auth/schemas.py', 'backend/app/modules/categorias/schemas.py']
```backend/app/modules/admin/schemas.py (keyword)
"""Schemas Pydantic para el módulo de administración."""

import math
from datetime import datetime
from decimal import Decimal
```

## P0178 [ghost] `Ryanesok/AICostEstimationModel`
- cited: `auto_configure.py`
- task : - [x] 2.1 Buat `pipeline/build.py` dengan menyalin isi `auto_configure.py` sebagai fungsi `configure()` || - [x] 5.1 Hapus `auto_configure.py` dari root setelah `pipeline
- why  : 有候选，需人读 | cands=['pipeline/build.py']
```pipeline/build.py (keyword)
"""
pipeline/build.py — Konfigurasi dan pelatihan model dalam satu modul.

Cara pakai:
    python pipeline/build.py              # configure + train (build_all)
```

## P0179 [ghost] `SC0RED/sc0red-services`
- cited: `test_reanalyse_handler.py`
- task : - [x] 1.5.2 ``test_reanalyse_handler.py`` extension (or existing test file): verify S3 delete + ``pdf_export`` clear happen on re-analyse, S3 failure doesn't fail re-anal
- why  : 有候选，需人读 | cands=['backend/src/handlers/pdf_export_handlers.py', 'backend/src/handlers/pdf_export_storage.py', 'backend/tests/unit/handlers/test_pdf_export_handlers.py']
```backend/src/handlers/pdf_export_handlers.py (keyword)
"""Async PDF export handlers — POST + GET status.

POST /api/export/pdf/<id>: serves cached (200 + presigned URL) or
async-enqueues a render (202). Concurrent clicks on a non-stale
``rendering`` row dedupe to 202 without a second invoke.
```

## P0183 [ghost] `ShockiTV/TALKER-Live`
- cited: `test_action_lifecycle.py`
- task : - [x] ~~2.14 Create `test_action_lifecycle.py`~~ — **reverted**: ACTION is not a real EventType (only 14 exist); `action` is a context field on ARTIFACT/TASK events. File
- why  : 有候选，需人读 | cands=['bin/lua/infra/STALKER/factions.lua', 'gamedata/configs/archive/talker_factions.xml', 'openspec/changes/archive/2026-02-21-lua-refactoring-rest/specs/script-logic-extraction/spec.md']
```bin/lua/infra/STALKER/factions.lua (keyword)
local logger = require("framework.logger")

local factions = {
	killer = {
		name = "Mercenary",
```

## P0190 [ghost] `TomCC7/can-motor-control`
- cited: `examples/single_arm.py`
- task : - [x] 9.3 Impl: `examples/single_arm.py` matching the design.md Python API surface example || - [x] 9.4 Test: CI pytest runs `examples/single_arm.py --mock` mode (env-con
- why  : 有候选，需人读 | cands=['crates/can-motor-control/examples/single_arm.rs', 'tests/python/test_integration_single_arm.py']
```crates/can-motor-control/examples/single_arm.rs (stem)
//! End-to-end Rust example: open a single Damiao arm on SocketCAN, run a
//! 10-second 1 kHz MIT control loop holding zero position, disable.
//!
//! Usage:
//!
```

## P0194 [ghost] `ZyFalo/mabel`
- cited: `frontend/src/App.tsx`
- task : - [x] 10.2 Actualizar `frontend/src/App.tsx`: configurar React Router con todas las rutas — públicas (PublicRoute), protegidas (ProtectedRoute + ConsentGuard), admin (Pro
- why  : 有候选，需人读 | cands=['frontend/src/App.css', 'frontend/src/App.jsx']
```frontend/src/App.css (stem)
#root {
  max-width: 1280px;
  margin: 0 auto;
  padding: 2rem;
  text-align: center;
```

## P0214 [ghost] `datacoon/undatum`
- cited: `statistics.py`
- task : - [x] `statistics.py` - Engine selection, query errors
- why  : 有候选，需人读 | cands=['tests/test_statistics.py']
```tests/test_statistics.py (keyword)
"""Tests for statistics command."""

import os
import tempfile
from unittest.mock import MagicMock, patch
```

## P0215 [ghost] `davidyang013/tmd`
- cited: `skills.sh`
- task : - [x] 3.2 Implement `import_skillssh(project_root, owner_repo, skill_name?)`: fetch using skills.sh convention (align with `src/utils/skillssh.ts`), convert to TMD layout
- why  : 有候选，需人读 | cands=['apps/desktop/src-tauri/src/skills.rs', 'src/commands/skills.ts', 'src/utils/skills.ts']
```apps/desktop/src-tauri/src/skills.rs (stem)
//! Skills service: thin wrapper over the `tmd-skills` crate.
//! All CRUD and import logic is implemented in `tmd_skills`; this module re-exports
//! types and functions for Tauri command handlers.
//!
//! File-based operations (for CLI compatibility):
```

## P0218 [ghost] `dmastrorillo/tai`
- cited: `dist/core/homebrew/Casks/tai.rb`
- task : - [x] 3.3 Run snapshot for core. Verified locally: `tai_<os>_<arch>.tar.gz` (+ `.zip` for Windows) all produced under `dist/core/`, extracted `tai_darwin_arm64.tar.gz`; `
- why  : 有候选，需人读 | cands=['.goreleaser.core.yaml', 'core/cmd/tai/main.go', 'core/cmd/tai/main_test.go']
```.goreleaser.core.yaml (keyword)
# GoReleaser configuration for the `tai` core binary.
#
# Spec: openspec/changes/release-cycle/specs/release-cycle/spec.md
#   ("GoReleaser configuration layout" requirement).
#
```

## P0225 [ghost] `enviniom/nexokit`
- cited: `router_test.go`
- task : - [x] 2.5 `internal/server/router.go`: accept `errorLog *slog.Logger`; order `RequestID → gin.LoggerWithWriter → Logger → ErrorLogger → Recovery → CORS` (+ `RateLimit` wh
- why  : 有候选，需人读 | cands=['internal/server/router.go']
```internal/server/router.go (keyword)
package server

import (
	"io"
	"log/slog"
```

## P0230 [ghost] `fjpulidop/specrails-desktop`
- cited: `theme-palette.test.ts`
- task : - [x] 7.1 Refactor `client/src/lib/dracula-colors.ts` → `client/src/lib/theme-palette.ts`; export `getActivePalette(themeId)` and update `__tests__/dracula-colors.test.ts
- why  : 有候选，需人读 | cands=['client/src/lib/theme-palette.ts']
```client/src/lib/theme-palette.ts (keyword)
/**
 * Active-theme palette accessor.
 *
 * Components that render to non-CSS surfaces (Recharts, xterm) read their
 * palette from here. The active theme is read from `<html data-theme="...">`
```

## P0233 [ghost] `gAmUssA/flink-sql-playground`
- cited: `driver.css`
- task : - [x] 1.1 Add Driver.js CSS (`driver.css`) link to `<head>` in `index.html` — verify it loads alongside Monaco Editor styles
- why  : 有候选，需人读 | cands=['src/main/resources/static/index.html']
```src/main/resources/static/index.html (keyword)
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
```

## P0238 [ghost] `giuliabertea/backlog2spec-agent`
- cited: `BudgetExceededException.cs`
- task : - [x] 1.1 Create `Exceptions/` directory and add `BudgetExceededException.cs` with `decimal CurrentCost`, `decimal BudgetLimit` properties, and a `Message` that reads `$"
- why  : 有候选，需人读 | cands=['src/Backlog2Spec.Cli/Ado/AdoExceptions.cs']
```src/Backlog2Spec.Cli/Ado/AdoExceptions.cs (keyword)
namespace Backlog2SpecAgent.Cli.Ado;

public sealed class AdoNotFoundException : Exception
{
    public int WorkItemId { get; }
```

## P0241 [ghost] `hhs4607/ResearchBOT`
- cited: `PRB/pipeline/filter.py`
- task : - [x] 4.1 Create `src/services/dedup_service.py` — port UnionFind + DOI/fuzzy-title dedup from PRB/pipeline/filter.py
- why  : 有候选，需人读 | cands=['src/services/dedup_service.py']
```src/services/dedup_service.py (keyword)
"""Paper deduplication service.

Dedup strategy:
1. DOI exact match (primary)
2. Cross-source ID match (openalex_id, s2_id, arxiv_id)
```

## P0246 [ghost] `ipproyectosysoluciones/mlm-platform`
- cited: `frontend/src/services/api.ts`
- task : - [x] 4.1 Modificar `frontend/src/services/api.ts` — agregar al `adminService` existente: `getAdminProperties`, `createProperty`, `updateProperty`, `deleteProperty`, `get
- why  : 有候选，需人读 | cands=['frontend/e2e/mock-api.ts']
```frontend/e2e/mock-api.ts (keyword)
/**
 * @fileoverview Central mock API handler for Playwright E2E tests
 * @description Intercepts all /api/* requests and returns realistic mock data
 *              so tests can run without a running backend server.
 *
```

## P0251 [ghost] `jankneumann/agentic-assistant`
- cited: `agent-coordinator/scripts/langfuse_hook.py`
- task : - [x] **4.3** Write `docs/observability.md` including these required sections: Quickstart (docker-compose up, env vars, run assistant); **Delivery guarantees** (shutdown-
- why  : 有候选，需人读 | cands=['docs/observability.md']
```docs/observability.md (keyword)
# Observability

This document explains how to enable and operate the optional Langfuse-backed
observability layer for `agentic-assistant`. The layer is fully opt-in: the
default install ships with a noop provider and zero behavioral change, so you
```

## P0252 [ghost] `jankneumann/agentic-content-analyzer`
- cited: `config.py`
- task : - [x] 1.3 Create `src/telemetry/otel_setup.py` with OTel setup (replaces config.py)
- why  : 有候选，需人读 | cands=['.beads/config.yaml', 'src/telemetry/otel_setup.py', 'tests/test_telemetry/test_otel_setup.py']
```.beads/config.yaml (stem)
# Beads Configuration File
# This file configures default behavior for all bd commands in this repository
# All settings can also be set via environment variables (BD_* prefix)
# or overridden with command-line flags

```

## P0260 [ghost] `keven1024/015`
- cited: `notify.go`
- task : - [x] 6.1 在 `worker/internal/tasks/` 中新建 `notify.go`（或复用 `share.go`），实现 `loadI18nBundle() *i18n.Bundle`：在包级别 `sync.Once` 初始化，加载 `worker/internal/i18n/active.*.toml` 所有文件
- why  : 有候选，需人读 | cands=['openspec/changes/archive/2026-04-29-share-download-notify/tasks.md', 'openspec/changes/archive/2026-05-01-add-webhook-body-and-fix-curl-import/tasks.md', 'worker/internal/tasks/file.go']
```openspec/changes/archive/2026-04-29-share-download-notify/tasks.md (keyword)
## 1. 共享模型层

- [x] 1.1 在 `pkg/models/share.go` 中新增 `NotifyWebhook` 结构体（字段：`URL`、`Method`、`Headers map[string]string`、`BodyType`、`Body`，JSON tag 与前端保持一致：`bodyType`）
- [x] 1.2 移除 `RedisShareInfo.NotifyEmail []string`（旧字段），新增 `HasNotify bool`、`NotifyTypes []string`、`NotifyEmails []string`、`NotifyWebhooks []NotifyWebhook`、`Locale string`

```

## P0262 [ghost] `kleer-la/crm`
- cited: `format.html`
- task : - [x] 5.2 Ensure `format.html` fallback continues to redirect to the task show page (for the `tasks/index` full-page flow)
- why  : 有候选，需人读 | cands=['app/javascript/controllers/index.js', 'app/views/admin/canned_responses/index.html.erb', 'app/views/admin/users/index.html.erb']
```app/javascript/controllers/index.js (keyword)
// Import and register all your controllers from the importmap via controllers/**/*_controller
import { application } from "controllers/application"
import { eagerLoadControllersFrom } from "@hotwired/stimulus-loading"
eagerLoadControllersFrom("controllers", application)
```

## P0263 [ghost] `kno/kInorA`
- cited: `apps/web/src/middleware.ts`
- task : - [x] [PR4][WEB] 2.1 Create `apps/web/src/middleware.ts` — checks for session cookie/token on protected routes (path-based matcher), redirects to `/login` when no session
- why  : 有候选，需人读 | cands=['apps/mobile/src/screens/LoginScreen.tsx', 'apps/web/src/app/(auth)/login/__tests__/page.test.tsx', 'apps/web/src/app/(auth)/login/__tests__/submit-login.test.ts']
```apps/mobile/src/screens/LoginScreen.tsx (keyword)
/**
 * Mobile login screen — email/password form + Google Sign-In button.
 *
 * Uses the pure `validateCredentials` function for immediate form
 * validation and `proxyMobileSocialCallback` for the social-login
```

## P0264 [ghost] `koldovsky/weather-explorer`
- cited: `leaflet/dist/leaflet.css`
- task : - [x] Import `leaflet/dist/leaflet.css` in `app/layout.tsx`
- why  : 有候选，需人读 | cands=['app/layout.tsx']
```app/layout.tsx (keyword)
import type { Metadata } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "leaflet/dist/leaflet.css";
import "./globals.css";

```

## P0266 [ghost] `lgili/skillex`
- cited: `src/sync.js`
- task : - [x] 4.4 Convert `src/sync.js` → `src/sync.ts`; return `SyncResult[]` / `SyncPreview[]`, throw `SyncError`
- why  : 有候选，需人读 | cands=['src/sync.ts']
```src/sync.ts (stem)
import * as path from "node:path";
import { ensureDir, readJson, readText, removePath, writeText } from "./fs.js";
import { getAdapter } from "./adapters.js";
import type {
  InstalledSkillDocument,
```

## P0268 [ghost] `lotus-key/lotus-key`
- cited: `OpenKey.mm`
- task : - [x] 4.1 Phân tích OpenKey.mm - CGEventTap implementation
- why  : 有候选，需人读 | cands=['OpenKey']

## P0272 [ghost] `manufarfaro/colonia-gtfs`
- cited: `lib/google-maps/loader.ts`
- task : - [x] 10.1 Run `npm test --coverage` inside `viewer/` and confirm 100% on stmts/branches/funcs/lines; document any new exclusions in `vitest.config.ts` next to `component
- why  : 有候选，需人读 | cands=['.github/workflows/viewer-smoke.yml', '.github/workflows/viewer.yml', 'openspec/changes/archive/2026-05-20-viewer-shell-and-api/.openspec.yaml']
```.github/workflows/viewer-smoke.yml (keyword)
name: Viewer Smoke

on:
  pull_request:
    paths:
```

## P0275 [ghost] `mckinsey/agents-at-scale-ark`
- cited: `services/ark-api/ark-api/src/ark_api/services/mcp_auth_cache.py`
- task : - [x] 2.3 `services/ark-api/ark-api/src/ark_api/services/mcp_auth_cache.py` — TTL'd cache addressable by `auth_id` and `state`; delete-on-lookup for the callback path
- why  : 有候选，需人读 | cands=['services/ark-dashboard/ark-dashboard/__tests__/unit/atoms/internal-states.test.ts', 'services/ark-dashboard/ark-dashboard/atoms/internal-states.ts']
```services/ark-dashboard/ark-dashboard/__tests__/unit/atoms/internal-states.test.ts (keyword)
import { createStore } from 'jotai';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';

import {
  experimentalFeaturesDialogOpenAtom,
```

## P0276 [ghost] `memee/agent`
- cited: `src/agent/loop.py`
- task : - [x] 3.1 Create `src/agent/loop.py` with `run()` function
- why  : 有候选，需人读 | cands=['tests/test_loop.py']
```tests/test_loop.py (keyword)
from unittest.mock import MagicMock, patch
import pytest

from agent.conversation import Conversation
from agent.run import run
```

## P0278 [ghost] `mfuhrmann/spieli`
- cited: `backends.js`
- task : - [x] 1.1 Backend `bbox` is cached on the existing registry-poll path (`app/src/hub/registry.js::loadBackend`); this section augments it with the new fields rather than i
- why  : 有候选，需人读 | cands=['app/src/hub/bboxRouter.js']
```app/src/hub/bboxRouter.js (keyword)
// Hub bbox router (P2 §1.3).
//
// Pure function: given a viewport bbox in WGS84 and the current backends
// list, return the subset whose own bbox intersects the viewport.
// The hub orchestrator uses this so a Paris user's moveend doesn't query
```

## P0279 [ghost] `mhuot/princess`
- cited: `tests/test_bot_pickup.py`
- task : - [x] 2.4 In `tests/test_ai.py` (or a new `tests/test_bot_pickup.py`), add a test that constructs a room-like scenario where a bot's `decide()` returns a play the engine 
- why  : 有候选，需人读 | cands=['tests/test_ai.py']
```tests/test_ai.py (keyword)
#!/usr/bin/env python3
"""
Tests for the AI heuristic.

Copyright 2026 Mike Huot
```

## P0280 [ghost] `michaelhao/backend`
- cited: `docs/user-management-spec.html`
- task : - [x] 3.1 從 spec.md 產生 `docs/user-management-spec.html`（單檔自包含、零外部資源，範本 `docs/auth-spec.html`）
- why  : 有候选，需人读 | cands=['docs/auth-spec.html']
```docs/auth-spec.html (keyword)
<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
```

## P0287 [ghost] `nergal-perm/test-to-spec-idea-plugin`
- cited: `Scenario.java`
- task : - [x] 5.1 Create `src/test/kotlin/ewc/openspec/testlink/ScenarioLineMarkerProviderJavaTest.kt` with `Scenario.java` added to fixture and first test: single `@Scenario` → 
- why  : 有候选，需人读 | cands=['src/test/kotlin/ewc/openspec/testlink/Scenario.kt', 'src/test/kotlin/ewc/openspec/testlink/ScenarioLineMarkerProviderJavaTest.kt']
```src/test/kotlin/ewc/openspec/testlink/Scenario.kt (stem)
package ewc.openspec.testlink

@Repeatable
@Target(AnnotationTarget.FUNCTION)
@Retention(AnnotationRetention.SOURCE)
```

## P0288 [ghost] `nikitaclicks/obsidian-openagent`
- cited: `main.js`
- task : - [x] 1.3 Add `esbuild.config.mjs` producing a single `main.js` bundle (external: `obsidian`)
- why  : 有候选，需人读 | cands=['src/main.ts', 'esbuild.config.mjs']
```src/main.ts (stem)
import { Notice, Plugin, TFile, WorkspaceLeaf } from "obsidian";
import { ConsentManager } from "./consent/manager";
import { UndoBuffer } from "./consent/undo";
import { AiAgentSettingsTab, DEFAULT_SETTINGS, type PluginSettings } from "./settings";
import { ToolRegistry } from "./tools/registry";
```

## P0294 [ghost] `ora-space/desktop`
- cited: `docs/schema.sql`
- task : - [x] 1.2 Add the initial `0001` migration with explicit Rust-owned `up` and `down` SQL based on `docs/schema.sql`, including creation of the `migrations` tracking table 
- why  : 有候选，需人读 | cands=['docs/database-migrations.md', 'openspec/changes/archive/2026-05-08-add-database-migration-runner/specs/database-migrations/spec.md', 'openspec/specs/database-migrations/spec.md']
```docs/database-migrations.md (keyword)
# Database Migrations

Ora keeps SQLite migration definitions in Rust code inside `ora-db` rather than as standalone `.sql` files.

## Rules
```

## P0296 [ghost] `pablo0825/2025-05-personalReceipt`
- cited: `src/tests/hooks/useGeneratePDF.test.ts`
- task : - [x] 2.1 Hook-layer tests verify saveAs is called：刪除 `src/tests/hooks/useGeneratePDF.test.ts` 與 `src/tests/hooks/useGeneratePostalPDF.test.ts` || - [x] 2.2 建立 `src/tests
- why  : 有候选，需人读 | cands=['src/tests/utils/buildPDF.test.ts', 'src/utils/buildPDF.ts']
```src/tests/utils/buildPDF.test.ts (keyword)
import { describe, it, expect, vi, beforeEach, afterEach, beforeAll } from "vitest";
import { PDFDocument } from "pdf-lib";
import { buildPDF } from "../../utils/buildPDF";

const bankData = {
```

## P0313 [ghost] `runtime-env/runtime-env`
- cited: `runtime-env.d.ts`
- task : - [x] 1.4 Correct `.gitignore` instructions for `runtime-env.d.ts`.
- why  : 有候选，需人读 | cands=['.gitignore', 'examples/comprehensive-vite/.gitignore', 'examples/comprehensive-webpack/.gitignore']
```.gitignore (keyword)
node_modules
.DS_Store
dist
bin
dist-ssr
```

## P0326 [ghost] `tobagin/karere`
- cited: `src/lib.rs`
- task : - [x] 1.3 Create `src/accounts.rs` and add `pub mod accounts;` to `src/lib.rs` (or `main.rs`).
- why  : 有候选，需人读 | cands=['src/accounts.rs', 'src/main.rs']
```src/accounts.rs (keyword)
//! Persistent multi-account store (M20).
//!
//! # JSON layout
//! All accounts live in a single file at
//! `$XDG_DATA_HOME/karere/accounts/accounts.json` (fallback
```

## P0329 [ghost] `tumf/kani`
- cited: `tests/test_config.py`
- task : - [x] Add a typed configuration field for tools capability detection policy with a backward-compatible default of `declared` (verification: unit - `tests/test_config.py` 
- why  : 有候选，需人读 | cands=['tests/test_cli.py']
```tests/test_cli.py (keyword)
"""Tests for kani CLI — config error handling and init command."""

from __future__ import annotations

import json
```

## P0349 [ghost] `CyberdyneCorp/excalidraw-native`
- cited: `rough.js`
- task : - [x] 3.1 Port rough.js to `rough-kotlin`: hachure + solid fills, sloppiness/roughness, seeded RNG
- why  : 有候选，需人读 | cands=['android/rough-kotlin/build.gradle.kts', 'android/rough-kotlin/src/main/kotlin/com/excalidraw/rough/Curves.kt', 'android/rough-kotlin/src/main/kotlin/com/excalidraw/rough/Hachure.kt']
```android/rough-kotlin/build.gradle.kts (keyword)
plugins {
    alias(libs.plugins.kotlin.jvm)
}

dependencies {
```

## P0361 [ghost] `leandrosflora/logistica-marketplace-demo-arch`
- cited: `Program.cs`
- task : - [x] 7.4 Criar `docs/runbooks/observability-local.md` com: como iniciar a stack (`--profile observability`), URLs de acesso (Jaeger `:16686`, Grafana `:3000`, Prometheus
- why  : 有候选，需人读 | cands=['docs/runbooks/observability-local.md']
```docs/runbooks/observability-local.md (keyword)
# Runbook — Observabilidade Local

## Objetivo

Inicializar e usar a stack de observabilidade local (Prometheus, Grafana, Jaeger) para diagnosticar requisições E2E, visualizar métricas e rastrear spans entre microservices do case Meli Envios.
```

## P0364 [ghost] `mnehpets/page`
- cited: `index.html`
- task : - [x] 8.3. URL path derivation: regular files keep extension (e.g. `blog/hello-world.md` → `/blog/hello-world.md`); index files (`index.html` > `index.htm` > `index.md`) 
- why  : 有候选，需人读 | cands=['example/content-site/public/blog/index.md', 'example/content-site/public/index.md', 'example/content-site/public/blog/hello-world.md']
```example/content-site/public/blog/index.md (stem)
---
title: Blog
layouts: [blog-index, default]
---
```

## P0366 [ghost] `oioi555/openwhispr-aur`
- cited: `whisper.cpp`
- task : - [x] 2.1 Rewrite `openwhispr-vulkan/PKGBUILD` based on the tested local package tree: dual source (app + whisper.cpp fork), `_whisper_cpp_ver` variable, `makedepends`, `
- why  : 有候选，需人读 | cands=['openwhispr-bin/PKGBUILD', 'openwhispr-vulkan/PKGBUILD']
```openwhispr-bin/PKGBUILD (keyword)
pkgname=openwhispr-bin
pkgver=1.6.10
pkgrel=1
pkgdesc="Voice-to-text dictation app with local Whisper/Parakeet and cloud models"
arch=('x86_64')
```

## P0373 [ghost] `zikolach/siglyph`
- cited: `keybindings.ts`
- task : - [x] 1.1 Re-read current upstream `pi-tui` `keybindings.ts`, `components/editor.ts`, and related key parser helpers before coding
- why  : 有候选，需人读 | cands=['openspec/changes/archive/2026-06-06-port-missing-pi-tui-components/.openspec.yaml', 'openspec/changes/archive/2026-06-06-port-missing-pi-tui-components/design.md', 'openspec/changes/archive/2026-06-06-port-missing-pi-tui-components/proposal.md']
```openspec/changes/archive/2026-06-06-port-missing-pi-tui-components/.openspec.yaml (keyword)
schema: spec-driven
created: 2026-06-06
```

## P0385 [ghost] `Thuemer/Nethera`
- cited: `Reveal.js`
- task : - [x] 1.1 Datei `Documentation/revealjs/nethera-abschlusspraesentation.html` erstellen mit Reveal.js 5.2.1 CDN-Links (reset.css, reveal.css, white.css als Basis) || - [x]
- why  : 有候选，需人读 | cands=['Documentation/revealjs/nethera-abschlusspraesentation.html']
```Documentation/revealjs/nethera-abschlusspraesentation.html (keyword)
<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
```

## P0403 [ghost] `SibusisoMadlala/Ikhayacapitalfund`
- cited: `tailwind.config.ts`
- task : - [x] 1.2 Confirm whether a `tailwind.config.ts` (or `.js`) file exists; create one if absent, or locate the Tailwind config entry in `vite.config.ts` / `postcss.config.m
- why  : 有候选，需人读 | cands=['vite.config.ts', 'postcss.config.mjs']
```vite.config.ts (keyword)
import { defineConfig } from 'vite'
import path from 'path'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'

```

## P0406 [ghost] `bwendell/Runbook-Synthesizer`
- cited: `DefaultContextEnrichmentService.java`
- task : - [X] 2.1 Create `DefaultContextEnrichmentService.java` in `enrichment/`
- why  : 有候选，需人读 | cands=['src/main/java/com/oracle/runbook/enrichment/ContextEnrichmentService.java', 'src/main/java/com/oracle/runbook/enrichment/LogSourceAdapter.java', 'src/main/java/com/oracle/runbook/enrichment/MetricsSourceAdapter.java']
```src/main/java/com/oracle/runbook/enrichment/ContextEnrichmentService.java (keyword)
package com.oracle.runbook.enrichment;

import com.oracle.runbook.domain.Alert;
import com.oracle.runbook.domain.EnrichedContext;
import java.util.concurrent.CompletableFuture;
```

## P0408 [ghost] `carrizoja/walter-entrenamiento-website`
- cited: `dist/404.html`
- task : - [x] 4.1 Run `npm run build` and confirm `dist/404.html` is emitted
- why  : 有候选，需人读 | cands=['src/pages/404.astro']
```src/pages/404.astro (stem)
---
import Layout from '../layouts/Layout.astro';
import PrimaryButton from '../components/ux/PrimaryButton.astro';

const title = 'Página no encontrada — Walter Entrenamiento';
```

## P0410 [ghost] `ecafe8/oc-template`
- cited: `exports/rpc.ts`
- task : - [x] 1.2 验证生成命令仍能正确产出 `exports/rpc.ts` 与相关 RPC 产物。
- why  : 有候选，需人读 | cands=['apps/web-template/scripts/generate-rpc.ts']
```apps/web-template/scripts/generate-rpc.ts (keyword)
#!/usr/bin/env bun
/**
 * RPC Hook Generator
 *
 * Reads backend route definitions from server-oc-api and generates:
```

## P0412 [ghost] `gedeon1107/anne-royal-boissons`
- cited: `auth.js`
- task : - [x] 3.1 Installer et configurer NextAuth.js v5 (auth.js) avec Prisma adapter
- why  : 有候选，需人读 | cands=['anne-royal-boissons/src/auth.ts']
```anne-royal-boissons/src/auth.ts (stem)
import { PrismaAdapter } from "@auth/prisma-adapter";
import NextAuth from "next-auth";
import Credentials from "next-auth/providers/credentials";
import bcrypt from "bcryptjs";
import { prisma } from "@/lib/prisma";
```

## P0435 [ghost] `LuSrackhall/KeyTone`
- cited: `flow.ts`
- task : - [x] 10.1 在types/export-flow.ts中添加类型定义 || - [x] 在 `export-flow.ts` 的 `ApplySignatureConfigPayload` 中添加 `authorizationUUID` 字段
- why  : 有候选，需人读 | cands=['frontend/src/types/export-flow.ts']
```frontend/src/types/export-flow.ts (keyword)
/**
 * 在导出 KeyTone 专辑之前，在前端和 SDK 之间共享的有效负载，用于应用签名决策。
 */
export interface ApplySignatureConfigPayload {
  albumPath: string; // 签名专辑的路径
```

## P0438 [ghost] `Vinny1892/octantis`
- cited: `distributed/producer.py`
- task : - [x] 5.2 Implement `ingester` runner: fan-in Ingester plugins → serialise SDK Events as JSON → produce to Redpanda topic (`distributed/producer.py`)
- why  : 有候选，需人读 | cands=['openspec/changes/implement-plugin-architecture/specs/otlp-grpc-ingester/spec.md', 'openspec/changes/implement-plugin-architecture/specs/otlp-http-ingester/spec.md', 'openspec/changes/implement-plugin-architecture/specs/otlp-ingester-orchestrator/spec.md']
```openspec/changes/implement-plugin-architecture/specs/otlp-grpc-ingester/spec.md (keyword)
## ADDED Requirements

### Requirement: OTLP gRPC ingester implements the SDK Ingester Protocol
The OTLP gRPC ingester MUST implement the `octantis_plugin_sdk.Ingester` Protocol as a dedicated plugin (separate from the HTTP ingester — one transport per plugin, per the Single Responsibility Principle). Its `setup(config)` MUST create a gRPC server bound to the configured port. Its `start()` MUST bind the gRPC listener. Its `stop()` MUST gracefully stop the gRPC server. Its `events()` MUST yield SDK `Event` objects parsed from the gRPC stream.

```

## P0452 [ghost] `emanuel-git-bot/SafeTrain`
- cited: `utils/pdfGenerator.js`
- task : - [x] 1.2 Atualizar `utils/pdfGenerator.js` para ler e aplicar cor (RGB via hex-to-rgb conversion), familia da fonte (Helvetica, Times, Courier) e estilo (bold/normal)
- why  : 有候选，需人读 | cands=['server/src/utils/pdfGenerator.ts']
```server/src/utils/pdfGenerator.ts (stem)
import { PDFDocument, rgb, StandardFonts, PDFFont } from 'pdf-lib';
import QRCode from 'qrcode';

export async function generateCertificatePDF(certificate: any, template: any, user: any, course: any): Promise<Buffer> {
  const pdfDoc = await PDFDocument.create();
```

## P0453 [ghost] `esneiderbravo/quinecta`
- cited: `YYYYMMDDHHMMSS_<description>.sql`
- task : - [x] 4.1 Update the `Supabase Migration Standards` section in `CLAUDE.md`: change naming convention from `NNN_<description>.sql` to `YYYYMMDDHHMMSS_<description>.sql` wi
- why  : 有候选，需人读 | cands=['CLAUDE.md', 'frontend/CLAUDE.md']
```CLAUDE.md (keyword)
# Quinecta — Project Memory

## What this project is

**Quinecta** is a Python/FastAPI ML engine that clusters business companies registered at the Santa Marta Chamber of Commerce and returns explainable insights per company. It is consumed by a Laravel application via REST JSON.
```

## P0455 [ghost] `gerardoSV95/WEFE_page_`
- cited: `src/script.js`
- task : - [x] 2.1 Quitar `<script src="/src/script.js"></script>` de `index.html` || - [x] 2.2 Eliminar el archivo `src/script.js`
- why  : 有候选，需人读 | cands=['index.html']
```index.html (keyword)
<!doctype html>
<html lang="es">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/vite.svg" />
```

## P0463 [ghost] `sharf-shawon/Awesome-Bangladeshi-Devs`
- cited: `Fuse.js`
- task : - [x] 2.4 Implement `src/build_search_index.py` for Fuse.js index generation || - [x] 3.3 Create `site/index.njk` (Homepage) with Fuse.js search integration
- why  : 有候选，需人读 | cands=['src/build_search_index.py', 'site/index.njk', 'site/languages-index.njk']
```src/build_search_index.py (keyword)
import json
import os

def build_index():
    enriched_path = 'data/users-enriched.json'
```

## P0465 [ghost] `team-titans-unb/webTitans`
- cited: `index.html`
- task : - [x] 5.2 `npm run lint` rodado (informativo); não reintroduzir Vite, `index.html`, `vercel.json` nem `react-router-dom`
- why  : 有候选，需人读 | cands=['src/index.css', 'supabase/functions/cleanup-fila/index.ts', 'vercel.json']
```src/index.css (stem)
@tailwind base;
@tailwind components;
@tailwind utilities;

/* 
```

## P0468 [ghost] `trahkoi/peers`
- cited: `Logout.cshtml.cs`
- task : - [x] 4.1 Add a `OnPostLogout` handler (or dedicated `Logout.cshtml.cs`) that calls `HttpContext.SignOutAsync` and redirects to `/login`
- why  : 有候选，需人读 | cands=['openspec/changes/admin-auth/specs/admin-login/spec.md', 'src/Peers.Web/Pages/Login.cshtml', 'src/Peers.Web/Pages/Login.cshtml.cs']
```openspec/changes/admin-auth/specs/admin-login/spec.md (keyword)
## ADDED Requirements

### Requirement: Admin can log in with configured credentials
The system SHALL provide a login page at `/login` where an admin or coach enters a username and password. On success, an authentication cookie is issued and the admin is redirected to their intended destination. No registration flow exists — credentials are configured in app settings.

```

## P0480 [ghost] `yoqer/SEO-LLMS`
- cited: `skills.sh`
- task : # Tasks: Improve skills.sh Discoverability and GitHub Visibility || - [x] 1.1 Record current baseline from skills.sh (`skills`, `installs`, weekly installs per skill).
- why  : 有候选，需人读 | cands=['.claude/skills/competitive-analysis/SKILL.md', '.claude/skills/content-scoring/SKILL.md', '.claude/skills/schema-generator/SKILL.md']
```.claude/skills/competitive-analysis/SKILL.md (keyword)
---
name: competitive-analysis
description: Analyze AI-search competitors for a query and recommend ranking strategy. Use when users ask competitor analysis, who ranks, or competitive landscape.
---

```

