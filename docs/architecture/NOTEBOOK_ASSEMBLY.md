# Modular notebook assembly

Target architecture, 14 October 2026. This extends the active [documentation guideline](../product/DOCUMENTATION_GUIDELINE.md); persistent section fragments and an independent book outline remain to be implemented.

**Store the writing in independent sections, store their arrangement in a book outline, and reuse validated LaTeX fragments when building the book.** Rebuilding the PDF can change page numbers and navigation while leaving existing writing unchanged.

## Stored sections and the book outline

A writing section is a stable content unit, such as an investigation step, comparison, team introduction or student-written summary. Keep its engineering scope bounded rather than making one section the issue's entire changing history. It can contain several dated steps and can occupy part of a page or several pages. It is not necessarily one LaTeX `\section` command. Several sections may belong to one continuing issue; related issues can point to the same writing.

The outline is a separate, versioned tree. It stores book metadata, front matter, chapter/topic containers, their order, section references and appendix placement. Each selected section reference pins one exact writing revision. The same section appears once in the reading body; secondary indexes link to it.

Illustrative organization:

```text
Notebook
  Cover and edition details
  Event summaries, using the selected packaging profile
  Contents
  Team and shared research
    Team introduction
    Game analysis and strategy
  Robot A
    Drivebase
      Geometry comparison
      First build and retest
    Intake
      Initial design
      Feeding problem and adjustment
  Robot B
    Drivebase
    Intake
  Issue and chronological indexes
  Applicable appendices
```

This hierarchy is configurable. A new topic creates a container in the appropriate chapter, with its selected writing beneath it. Adding another dated step to an existing topic inserts a section reference there. Moving a section changes its outline placement; its source history and issue links remain intact.

Use separate layout roles for covers, chapter dividers, topic headings, writing sections, summaries and appendices. Chapter starts can have deliberate page breaks; ordinary short sections may share a page. Do not create a divider or a whole new chapter for every raw note.

## Three kinds of update

| Change | Required action |
| --- | --- |
| Student writing changes, or a source correction affects its claims. | Review and save a writing revision; mark affected writing as needing review. |
| No matching LaTeX fragment exists, or the selected writing, assets or local template changed. | Render and validate that fragment. |
| Section selection/order, topic placement, cover metadata, master layout or an included fragment changes. | Assemble and compile the master book, then validate global navigation and layout. |

Later work normally adds a new dated section. It does not dirty all older sections associated with the issue. A corrected source flags sections whose pinned dependencies and claims are affected. Reorganizing the book should not trigger new substantive writing.

Keep `needs update` useful in the interface, with a reason such as changed writing, corrected evidence, missing render or changed structure. Derive fragment freshness from its dependencies so that a forgotten flag cannot cause stale output. A writing review decision applies to an exact revision; render-cache validity is a separate decision.

## Reusing LaTeX fragments

Each cached fragment records its section revision, selected source revisions, asset hashes, relevant displayed metadata and the renderer/template inputs that produced it. Reuse it only when that fingerprint matches the requested snapshot and its stored bytes still pass integrity checks. A missing or corrupt artifact is rebuilt from verified inputs; changed source bytes under an unchanged immutable revision are an integrity failure.

Keep structured writing and provenance as the source of truth. The fragment is a generated, reusable artifact. Preserve old fragment versions when an edition depends on them. Use trusted templates with escaped student text and confined asset paths, continuing the existing renderer's approach; imported text is not executable LaTeX.

Fragments use stable labels and reference commands, not hard-coded page or chapter numbers. Avoid baking placement-dependent titles or numbering into their reusable bodies. If a fragment embeds metadata from another section, that metadata must be included in its dependency fingerprint. The master supplies the current headings, hierarchy and numbering.

One master document loads the selected fragments with `\input` and creates the cover, front matter, chapter dividers, contents, indexes, headers and footers. LaTeX supports split source files and generates contents from sectioning commands; contents information may require further compilation passes. [Learn LaTeX on longer documents](https://www.learnlatex.org/en/lesson-13).

Compile the entire selected edition until references and contents stabilize within the configured pass limit. Non-convergence fails the build; do not accept the last unstable PDF. Adding a topic near the front may shift every later page number even when those later fragments are reused. Reused LaTeX source is not a guarantee that its previous standalone PDF pages can be reused unchanged. A fragment check cannot establish the final book's pagination or layout.

## Build sequence

The content step and rendering step are distinct. Missing student writing is reported as a task; a missing fragment for existing writing can be generated automatically. Review previews may include clearly labelled drafts; fixed season editions follow the readiness and coverage rules in the guideline.

```text
snapshot = pin(outline, selected writing revisions, sources, assets, render inputs)
validate(snapshot: placement, coverage, mode-specific readiness and exact dependencies)

for section in snapshot.writing_sections:
    key = fingerprint(section, its dependencies, local render inputs)
    if no valid cached fragment matches key:
        fragment = render_latex(section)
        validate_fragment(fragment)
        store_fragment(key, fragment)
    else:
        fragment = reuse_cached_fragment(key)
    select_fragment_for_master(section, fragment)

master = assemble_outline(snapshot, selected fragments, cover and navigation)
compile_master_until_contents_and_references_stabilize(master)
validate_complete_book(snapshot, compiled PDF)
save_successful_preview_or_fixed_edition_atomically()
```

Pin the selected writing before rendering starts. Work arriving during a build belongs to a later request. Never substitute an issue's latest source revision into a frozen selection. A new build request may reuse a successful fragment from an earlier failed book build, but it must still pass all book checks.

Select each writing section in full. If it spans the work cutoff, choose a reviewed revision within scope, deliberately split it into reviewed sections, or adjust and disclose the scope. Never silently crop the writing at a date boundary.

On failure, retain the last successful notebook and every fixed edition. Save diagnostics with the failed attempt and identify the section or global problem. Never publish a partial build or silently omit a failed section. A no-change preview can return an existing matching result; a named edition still receives an explicit frozen selection and edition metadata. Add a delivery record when it is actually submitted.

## New topics and assistance

A structure planner may propose a topic, its parent chapter, a neutral title and placement based on existing issue/category metadata. Record those decisions in the outline rather than making each build invent a different organization. Apply known placement rules automatically; show uncertain placement as a review task. Deliberate structural edits remain available to the team.

Generate the mechanical front matter from supplied metadata and templates. Contents, page numbers, bookmarks and indexes come from the selected outline and compiled document. They do not require an AI model to guess names or page numbers. AI can assist with layout or propose organization, while student authors supply engineering explanations, reflective introductions, summaries and claims. Student approval of AI-written substantive prose is not an exception to the current [Student-Centered Policy](https://library.globalrobotics.org/hc/en-us/articles/51372675292820-Student-Centered-Policy).

Keep the existing AI-written demonstrations in explicit private TEST ONLY mode. An outline container with no student writing can be shown as pending in the workbench; it must not appear as a fabricated completed chapter in a judged edition.

## Validation and first implementation test

Validate that the outline has no parent cycles, duplicate body inclusions, unresolved section revisions or references to excluded targets. Check required layout roles and cover metadata, student writer attribution, ready revision selections, exact assets and disclosed omissions. Report unknown dates and missing evidence honestly. Do not equate a successful compile with engineering completeness or event acceptance.

Inspect the final PDF's cover, chapter transitions, contents destinations, bookmarks, page numbers, indexes, captions, readable figures and text flow. Detect unresolved references, duplicate labels, empty unintended topics and material clipping or overflow. Keep a section-to-page map for checking navigation; page numbers are output data, not stored writing identity.

Build the first assembly test with fictional student text and three small sections under two topics. Record fragment generation/reuse decisions so acceptance checks can verify:

1. An unchanged build reuses all section fragments.
2. Editing one writing section regenerates only its affected fragment; unchanged writing stays identical.
3. Adding a topic updates dividers, contents, bookmarks and later page references while reusing unaffected fragments.
4. A later dated step adds a section without invalidating earlier historical writing.
5. A correction to selected evidence flags affected writing for review; a reviewed correction appears in a later edition.
6. Reordering chapters rebuilds global numbering without rewriting their content.
7. Missing references, corrupt assets and compile failures leave the previous successful output intact.
8. Edition A retains its exact source and PDF bytes after edition B is built.

The existing [renderer contract](../../notebook-renderer-poc/CONTRACT.md) and [workflow API](../../workflow/API.md) remain descriptions of their current behavior. Implement this outline and cache as an extension, with an adapter for existing source records; do not relabel the current issue-wide synthesis as an implemented modular section system.
