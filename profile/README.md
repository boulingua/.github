<p align="center"><img src="https://boulingua.github.io/website/images/avatar.png" alt="Boulingua" width="160" /></p>

# Boulingua

Open language teaching and reading practice, created by **S. Le Boulanger**.
The suite serves teachers and learners, particularly in German schools, and
international learners of German.

[**Find a lesson or practice test**](https://boulingua.github.io/website/#course-finder)
in 18 languages. Choose a language, a level or school year, then a lesson.
The finder links to 4,320 lessons and their matching practice tests.
You can change the explanation language without losing your selection.

[Explore the website](https://boulingua.github.io/website/) ·
[Suite architecture](https://github.com/boulingua/.github/blob/main/docs/suite-architecture.md) ·
[October 2026 review and release limits](https://github.com/boulingua/.github/blob/main/docs/refinement-2026-10-30.md)

| Part of the suite | What it provides |
|---|---|
| [EFL](https://github.com/boulingua/efl) | [Study English](https://boulingua.github.io/efl/) · 20 courses with 240 units |
| [FLE](https://github.com/boulingua/fle) | [Study French](https://boulingua.github.io/fle/) · 20 courses with 240 units |
| [DaF](https://github.com/boulingua/daf) | [Study German](https://boulingua.github.io/daf/) · 20 courses with 240 units |
| [Boulingua Lab](https://github.com/boulingua/boulinguaLab) | Offline study with 60 bundled courses and 15 optional language editions |
| [Ressources](https://github.com/boulingua/ressources) | A curated catalogue with German, English and French discovery views |
| [Scriptbridge](https://github.com/boulingua/scriptbridge) | Optional, reversible alphabet practice in a browser extension |
| [Scriptlibrary](https://github.com/boulingua/scriptlibrary) | 18 original-language books, browser reading and 288 PDF variants |
| [Kit](https://github.com/boulingua/kit) | Shared Hugo components, design tokens, fonts, printable materials, audio tooling and checks |
| [Curriculum](https://github.com/boulingua/curriculum) | Descriptor IDs, source records and evidence-based course mapping |
| [Organisation](https://github.com/boulingua/.github) | Architecture decisions, repository roles and coordinated workflows |

## Open practice editions

The additional language collections each offer 20 courses, 240 lessons and
240 self-check assessments. Explanations on the course websites open in
English. Use the slider to switch to German, French or the course language.
The Latin edition focuses on reading and translation.

DaF, EFL and FLE have been editorially reviewed. The 15 additional editions
adapt situations and exercises from those courses using machine translation
and locally hosted language models. Their language review and classroom
trials are still pending. The [course notes](https://boulingua.github.io/website/about/)
describe the approach used by CTTIR, including the [KISSKI service at GWDG](https://kisski.gwdg.de/leistungen/2-02-llm-service/).

| A–I | J–P | P–U |
|---|---|---|
| [Arabic](https://boulingua.github.io/afl/) | [Japanese](https://boulingua.github.io/jfl/) | [Portuguese](https://boulingua.github.io/ple/) |
| [Chinese](https://boulingua.github.io/cfl/) | [Latin](https://boulingua.github.io/lle/) | [Russian](https://boulingua.github.io/rki/) |
| [Dutch](https://boulingua.github.io/nvt/) | [Norwegian](https://boulingua.github.io/nsf/) | [Spanish](https://boulingua.github.io/ele/) |
| [Greek](https://boulingua.github.io/gfl/) | [Persian](https://boulingua.github.io/pfa/) | [Turkish](https://boulingua.github.io/tfl/) |
| [Italian](https://boulingua.github.io/ils/) | [Polish](https://boulingua.github.io/pfl/) | [Ukrainian](https://boulingua.github.io/ufl/) |

[Browse the course map](https://boulingua.github.io/website/platforms/) ·
[Practise in pairs](https://boulingua.github.io/website/platforms/#partner) ·
[Study offline](https://boulingua.github.io/website/lab/#optional-editions)

## Platform and reuse

The earlier `pagegen`, `slidegen`, `sheetgen` and `audiogen` repositories are
archived. Kit contains their maintained successors.

Existing courses have browser lessons and committed printable materials.
Recordings and curriculum assertions have separate provenance and review
requirements. Neither a file's presence nor a passing website build proves
educational completeness. Each practice repository describes its scope in
AUSBAUPLAN.md and records remaining review steps in HANDOVER.md.

Code is MIT. Original Boulingua teaching content is CC BY-SA 4.0.
Books, fonts, voice models and external resources retain their own documented
licences. Consult the licence and provenance records for each project.

[Contact](https://boulingua.github.io/website/contact/) ·
[Impressum](https://boulingua.github.io/website/impressum/)
