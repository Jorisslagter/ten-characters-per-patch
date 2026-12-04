// Two-column conference-style template (Typst). Fonts ship with macOS: STIX / Times; code in Menlo.
#let paper(title: "", authors: "", affil: "", date: "", abstract: [], keywords: "", body) = {
  set document(title: title)
  set page(paper: "a4", margin: (x: 18mm, top: 20mm, bottom: 22mm), numbering: "1", number-align: center, columns: 2)
  set columns(gutter: 6.5mm)
  set text(font: ("STIXGeneral", "Times New Roman"), size: 9.6pt, lang: "en", region: "GB")
  set par(justify: true, leading: 0.56em, first-line-indent: 1em, spacing: 0.56em)
  show raw: set text(font: "Menlo", size: 7.6pt)
  set heading(numbering: "1.1")
  show heading.where(level: 1): it => block(above: 1.25em, below: 0.65em, text(size: 11pt, weight: "bold", it))
  show heading.where(level: 2): it => block(above: 1.0em, below: 0.55em, text(size: 9.8pt, weight: "bold", it))
  show heading.where(level: 3): it => text(size: 9.6pt, weight: "bold", style: "italic", it.body + [. ])
  show figure.caption: it => align(left, text(size: 8.3pt, [*#it.supplement #context it.counter.display(it.numbering).* #it.body]))
  show figure: set block(above: 1em, below: 1em)
  show link: set text(fill: rgb("#1f3f7a"))
  show figure.where(kind: table): set figure.caption(position: top)
  set table(stroke: none, inset: (x: 3.2pt, y: 2.4pt))
  show table: set text(size: 8pt)
  place(top + center, scope: "parent", float: true, clearance: 1.6em, {
    align(center, {
      text(size: 16pt, weight: "bold", title); v(0.5em)
      text(size: 10.5pt, authors); linebreak(); text(size: 9pt, style: "italic", affil); linebreak(); text(size: 9pt, date)
    })
    v(0.7em)
    pad(x: 9mm, { set par(first-line-indent: 0em); text(size: 9.2pt, [*Abstract.* #abstract]); v(0.35em); text(size: 8.6pt, [*Keywords:* #keywords]) })
  })
  body
}
#let rule = table.hline(stroke: 0.4pt)
#let tr = table.hline(stroke: 0.9pt)
