# Graph Report - Lamviec  (2026-12-28)

## Corpus Check
- Corpus is ~2,120 words - fits in a single context window. You may not need a graph.

## Summary
- 32 nodes · 40 edges · 5 communities (2 shown, 3 thin omitted)
- Extraction: 78% EXTRACTED · 22% INFERRED · 0% AMBIGUOUS · INFERRED: 9 edges (avg confidence: 0.81)
- Token cost: 105,036 input · 0 output

## Community Hubs (Navigation)
- Công cụ Graphify
- Tìm và cài skill
- Quy tắc viết tự nhiên

## God Nodes (most connected - your core abstractions)
1. `Skill discovery workflow (understand, leaderboard, search, verify, present, install)` - 5 edges
2. `graphify-out/graph.json` - 5 edges
3. `skills.sh leaderboard` - 3 edges
4. `Skill quality verification (install count, source reputation, GitHub stars)` - 3 edges
5. `J. Kiem tra truoc khi nop (pre-submit verification)` - 3 edges
6. `graphify-out/ knowledge graph directory` - 3 edges
7. `graphify query / path / explain / section` - 3 edges
8. `/graphify command` - 2 edges
9. `Skills CLI (npx skills)` - 2 edges
10. `anthropics/skills` - 2 edges

## Surprising Connections (you probably didn't know these)
- `Graphify skill registration (/graphify trigger)` --conceptually_related_to--> `Graphify usage rules for project`  [INFERRED]
  .claude/CLAUDE.md → CLAUDE.md
- `/graphify command` --conceptually_related_to--> `graphify-out/ knowledge graph directory`  [INFERRED]
  .claude/CLAUDE.md → CLAUDE.md
- `Skill quality verification (install count, source reputation, GitHub stars)` --semantically_similar_to--> `J. Kiem tra truoc khi nop (pre-submit verification)`  [INFERRED] [semantically similar]
  .claude/skills/find-skills/SKILL.md → .claude/skills/viet-tu-nhien/SKILL.md

## Hyperedges (group relationships)
- **Viet tu nhien writing rule sections A-J** — _claude_skills_viet_tu_nhien_skill_tu_ngu, _claude_skills_viet_tu_nhien_skill_tam_quan_trong, _claude_skills_viet_tu_nhien_skill_cau_truc_cau, _claude_skills_viet_tu_nhien_skill_ket_luan, _claude_skills_viet_tu_nhien_skill_nguon, _claude_skills_viet_tu_nhien_skill_giong_dieu, _claude_skills_viet_tu_nhien_skill_dinh_dang, _claude_skills_viet_tu_nhien_skill_trich_dan, _claude_skills_viet_tu_nhien_skill_giao_tiep, _claude_skills_viet_tu_nhien_skill_kiem_tra [EXTRACTED 1.00]
- **Graphify graph navigation toolset** — claude_graphify_cli_lookups, claude_graphify_query_path_explain, claude_wiki_index_md, claude_graph_report_md, claude_graph_json [EXTRACTED 1.00]
- **Recommended skill sources in the open skills ecosystem** — _claude_skills_find_skills_skill_vercel_labs_agent_skills, _claude_skills_find_skills_skill_anthropics_skills, _claude_skills_find_skills_skill_composiohq_awesome_claude_skills, _claude_skills_find_skills_skill_skills_sh [INFERRED 0.85]

## Communities (5 total, 3 thin omitted)

### Community 0 - "Công cụ Graphify"
Cohesion: 0.33
Nodes (10): Graphify skill registration (/graphify trigger), /graphify command, graphify-out/graph.json, graphify-out/GRAPH_REPORT.md, graphify structural lookup commands (def, callers, callees, chain, importers, tests, outline), graphify-out/ knowledge graph directory, graphify query / path / explain / section, Graphify usage rules for project (+2 more)

### Community 1 - "Tìm và cài skill"
Cohesion: 0.24
Nodes (7): anthropics/skills, ComposioHQ/awesome-claude-skills, Find Skills skill, Common skill categories, Skills CLI (npx skills), skills.sh leaderboard, vercel-labs/agent-skills

## Knowledge Gaps
- **4 isolated node(s):** `vercel-labs/agent-skills`, `ComposioHQ/awesome-claude-skills`, `Common skill categories`, `graphify-out/wiki/index.md`
  These have ≤1 connection - possible missing edges or undocumented components. (Counts symbols only; 12 node(s) total have ≤1 connection when file, concept and rationale nodes are included.)
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Viet tu nhien skill (natural Vietnamese writing rules)` connect `Quy tắc viết tự nhiên` to `Ý nghĩa và kiểm tra cuối`, `Nguồn và trích dẫn`?**
  _High betweenness centrality (0.308) - this node is a cross-community bridge._
- **Are the 3 inferred relationships involving `graphify-out/graph.json` (e.g. with `graphify structural lookup commands (def, callers, callees, chain, importers, tests, outline)` and `graphify query / path / explain / section`) actually correct?**
  _`graphify-out/graph.json` has 3 INFERRED edges - model-reasoned connections that need verification._
- **What connects `vercel-labs/agent-skills`, `ComposioHQ/awesome-claude-skills`, `Common skill categories` to the rest of the system?**
  _4 weakly-connected nodes found - possible documentation gaps or missing edges._
- **Why does `Skill quality verification (install count, source reputation, GitHub stars)` connect `Tìm và cài skill` to `Ý nghĩa và kiểm tra cuối`?**
  _High betweenness centrality (0.239) - this node is a cross-community bridge._
- **Why does `J. Kiem tra truoc khi nop (pre-submit verification)` connect `Ý nghĩa và kiểm tra cuối` to `Tìm và cài skill`, `Quy tắc viết tự nhiên`?**
  _High betweenness centrality (0.237) - this node is a cross-community bridge._