# TermShift

**Does postponing one annual course always delay graduation?** With a six-credit limit, the earliest finish moves from term 4 to term 6. With a four-credit limit, both plans already finish in term 6. The same missed course has a different cost depending on the student's other constraint.

**¿Qué cambia al aplazar una materia anual?** Con un tope de seis créditos, el egreso pasa del cuarto al sexto semestre. Con un tope de cuatro, aplazarla no añade tiempo. [Guía bilingüe y ejemplos](PLANNER.md).

TermShift pairs five English/Spanish rules for a fictional eight-course program with a local planner, an independent test oracle and a pinned Knolo V5 pack. It contains no student records or real institutional rules.

## Try the decision

Python 3.11+ with its standard library is sufficient for the planner.

~~~sh
python -B planner.py --lang es
python -B planner.py --cap 4 --defer-field
python -B planner.py --json
python -B -m unittest -v test_planner
~~~

| Credits per term | Take Field Methods at first opportunity | Skip the first offering | Extra terms |
|---|---|---|---|
| 6 | T4 | T6 | 2 |
| 4 | T6 | T6 | 0 |
| 3 | Infeasible | Infeasible | — |

At four credits, Field Methods and its lab consume the entire first term. Statistics cannot be completed in time for Analysis in T2. The next even offering of Analysis is T4 either way. At three credits, the mandatory pair never fits. The [worked plans](content/graduation-proof.md) give the bounds and show actual schedules. The tests compare breadth-first search against an independent enumeration in 38 configurations.

## Replay the evidence

Use Node.js 24 and npm. The dependency lock fixes the published Box, CLI and MCP packages. Installation needs the npm registry. Replay is local over stdio.

~~~sh
npm ci --ignore-scripts --no-audit --no-fund
npm test
npm run rebuild
~~~

* `npm test` mounts the checked-in [image](evidence/skills.v5) against its [pin](evidence/pin.json) and [policy](evidence/policy.json) with @knolo/mcp. It requests three searches, checks that each finds its intended rule and exports portable query receipts. It verifies and cites the committed receipts and compares the results against the included evidence.
* `npm run rebuild` builds a separate export from the five files in [content](content) in an isolated temporary home. It mounts that export, runs the same searches and verifies and cites fresh receipts. The command leaves the reference files untouched. Receipt IDs can differ.
* For a single offline check after installation, run the following from this directory.

~~~sh
npx --no-install knolo receipt verify evidence/pair.receipt.json --pack evidence/skills.v5
npx --no-install knolo receipt cite evidence/pair.receipt.json --pack evidence/skills.v5
~~~

| Query | Expected rule | Portable evidence |
|---|---|---|
| Field Methods annual window FM FL | [TS-01](content/annual-window.md) | [Receipt](evidence/annual.receipt.json) · [Verify](evidence/annual.verify.txt) · [Cite](evidence/annual.cite.json) |
| Taller de Campo Laboratorio correquisitos simultáneos | [TS-03](content/corequisites.md) | [Receipt](evidence/pair.receipt.json) · [Verify](evidence/pair.verify.txt) · [Cite](evidence/pair.cite.json) |
| credit cap graduation 4 credits 6 credits | [TS-04](content/credit-cap.md) | [Receipt](evidence/credits.receipt.json) · [Verify](evidence/credits.verify.txt) · [Cite](evidence/credits.cite.json) |

Each receipt covers retrieval against the pinned image. The planner and tests establish the schedule under the fictional rules. A verified citation alone cannot establish the answer. The export includes only the skills scope, with no private memory or transcripts.

## License and provenance

[Apache-2.0](LICENSE). Original fictional curriculum, code, examples and tests prepared with a coding agent for Julinho Plua. The [Knolo challenge](https://github.com/HiveForensics-AI/knolo-core/issues/294) entry uses Lane 3. No university or client material was used.
