// First sketch: one static region, two versions, and the ordinary IC path.
// Compile: typst compile region-ic.typ region-ic.pdf
#set page(width: 180mm, height: 112mm, margin: 8mm)
#set text(font: "TeX Gyre Termes", size: 10pt)
#set par(leading: 3pt, spacing: 0pt)

#let ink = rgb("252525")
#let accent = rgb("eaf0f4")
#let at(x, y, body) = place(top + left, dx: x * 1mm, dy: y * 1mm, body)
#let label(x, y, w, body) = at(x, y, block(width: w * 1mm)[#align(center)[#body]])
#let panel(x, y, w, h, body, fill: white) = at(x, y,
  block(width: w * 1mm, height: h * 1mm, inset: 2mm,
    stroke: 0.65pt + ink, fill: fill)[#align(center)[#body]])
#let segment(x, y, dx, dy) = at(x, y,
  line(end: (dx * 1mm, dy * 1mm), stroke: 0.65pt + ink))
#let right-arrow(x, y, length) = {
  segment(x, y, length, 0)
  at(x + length - 1.5, y - 0.85,
    polygon(fill: ink, (0mm, 0mm), (1.5mm, 0.85mm), (0mm, 1.7mm)))
}
#let down-arrow(x, y, length) = {
  segment(x, y, 0, length)
  at(x - 0.85, y + length - 1.5,
    polygon(fill: ink, (0mm, 0mm), (1.7mm, 0mm), (0.85mm, 1.5mm)))
}

#block(width: 164mm, height: 96mm)[
  #label(0, 0, 164)[*One static region:* #text(font: "TeX Gyre Cursor", size: 9pt)[return o.x + 1]]

  #panel(0, 15, 23, 13)[*RegionIC*\ region entry]
  #right-arrow(23, 21.5, 9)

  #panel(32, 13, 33, 32, fill: accent)[
    *Version B*\ #text(size: 8pt)[newest first]
    #v(2mm)
    guards + load #emph[x]\
    guards + add 1
    #v(2mm)
    #text(size: 8pt)[one fused CacheIR program]
  ]
  #panel(77, 13, 33, 32, fill: accent)[
    *Version A*
    #v(6mm)
    guards + load #emph[x]\
    guards + add 1
    #v(2mm)
    #text(size: 8pt)[one fused CacheIR program]
  ]
  #right-arrow(65, 21.5, 12)
  #label(63, 15, 16)[#text(size: 8pt)[miss]]
  #right-arrow(110, 21.5, 12)
  #label(108, 15, 16)[#text(size: 8pt)[miss]]
  #panel(122, 15, 42, 13)[*Region fallback*\ #text(size: 8pt)[may attach a new version]]
  #down-arrow(143, 28, 9)
  #label(123, 30, 17)[#text(size: 8pt)[exit 0]]

  #panel(120, 37, 44, 44)[
    *Ordinary Baseline*
    #v(2mm)
    #text(size: 9pt)[GetProp IC]
    #v(1mm)
    #box(stroke: 0.5pt + ink, inset: 1.5mm)[#text(size: 8pt)[stub → stub → FB]]
    #v(1mm)
    ↓
    #v(1mm)
    #text(size: 9pt)[Add IC]
    #v(1mm)
    #box(stroke: 0.5pt + ink, inset: 1.5mm)[#text(size: 8pt)[stub → stub → FB]]
  ]

  #segment(48.5, 45, 0, 42)
  #segment(93.5, 45, 0, 42)
  #label(49.5, 48, 18)[#text(size: 8pt)[success]]
  #label(94.5, 48, 18)[#text(size: 8pt)[success]]
  #segment(142, 81, 0, 6)
  #segment(48.5, 87, 93.5, 0)
  #down-arrow(93.5, 87, 4)
  #label(65, 92, 57)[Continue after region]

]
