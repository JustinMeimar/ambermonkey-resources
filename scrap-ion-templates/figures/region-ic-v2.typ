// First sketch: one static region, two versions, and the ordinary IC path.
// Compile: typst compile region-ic.typ region-ic.pdf
#set page(width: 180mm, height: 124mm, margin: 8mm)
#set text(font: "TeX Gyre Termes", size: 10pt)
#set par(leading: 3pt, spacing: 0pt)

#let ink = rgb("252525")
#let data-fill = rgb("e8eff6")
#let data-ink = rgb("255b89")
#let code-fill = rgb("f5ece5")
#let code-ink = rgb("b74718")
#let at(x, y, body) = place(top + left, dx: x * 1mm, dy: y * 1mm, body)
#let label(x, y, w, body) = at(x, y, block(width: w * 1mm)[#align(center)[#body]])
#let panel(x, y, w, h, body, fill: white, border: ink) = at(x, y,
  block(width: w * 1mm, height: h * 1mm, inset: 2mm,
    stroke: 0.65pt + border, radius: 1.5mm, fill: fill)[#align(center)[#body]])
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
#let failure(x, y, length) = {
  at(x, y, line(end: (length * 1mm, 0mm), stroke: (paint: ink, thickness: 0.65pt, dash: "dashed")))
  at(x + length - 1.8, y - 1,
    polygon(fill: white, stroke: 0.65pt + ink,
      (0mm, 0mm), (1.8mm, 1mm), (0mm, 2mm)))
}

#block(width: 164mm, height: 108mm)[
  #label(0, 0, 164)[*One static region:* #text(font: "TeX Gyre Cursor", size: 9pt)[return o.x + 1]]

  #panel(0, 15, 23, 13)[*RegionIC*\ region entry]
  #right-arrow(23, 21.5, 9)

  #panel(32, 15, 33, 13, fill: data-fill, border: data-ink)[
    *Region stub B*\ #text(size: 8pt)[fields · code · next]
  ]
  #panel(77, 15, 33, 13, fill: data-fill, border: data-ink)[
    *Region stub A*\ #text(size: 8pt)[fields · code · next]
  ]
  #right-arrow(65, 21.5, 12)
  #right-arrow(110, 21.5, 12)
  #panel(122, 15, 42, 13, fill: code-fill, border: code-ink)[*Region fallback*\ #text(size: 8pt)[may attach a new version]]
  #down-arrow(48.5, 28, 9)
  #down-arrow(93.5, 28, 9)
  #panel(32, 37, 33, 30, fill: code-fill, border: code-ink)[
    *Fused body B*
    #v(3mm)
    #text(font: "TeX Gyre Cursor", size: 8pt)[GuardShape\ LoadSlot\ GuardInt32\ AddInt32\ Return]
  ]
  #panel(77, 37, 33, 30, fill: code-fill, border: code-ink)[
    *Fused body A*
    #v(3mm)
    #text(font: "TeX Gyre Cursor", size: 8pt)[GuardShape\ LoadSlot\ GuardInt32\ AddInt32\ Return]
  ]
  #failure(65, 45, 12)
  #label(63, 39, 16)[#text(size: 8pt)[miss]]
  // A miss in the last body reaches the region fallback above.
  #at(110, 45, line(end: (7mm, 0mm), stroke: (paint: ink, thickness: 0.65pt, dash: "dashed")))
  #at(117, 21.5, line(end: (0mm, 23.5mm), stroke: (paint: ink, thickness: 0.65pt, dash: "dashed")))
  #failure(117, 21.5, 5)
  #label(109, 39, 10)[#text(size: 8pt)[miss]]
  #down-arrow(143, 28, 9)
  #label(123, 30, 17)[#text(size: 8pt)[exit 0]]

  #panel(122, 37, 42, 44, fill: code-fill, border: code-ink)[
    *Ordinary Baseline*
    #v(2mm)
    #text(size: 9pt)[GetProp IC]
    #v(1mm)
    #box(stroke: 0.5pt + data-ink, fill: data-fill, inset: 1.5mm)[#text(size: 8pt)[stub → stub → FB]]
    #v(1mm)
    ↓
    #v(1mm)
    #text(size: 9pt)[Add IC]
    #v(1mm)
    #box(stroke: 0.5pt + data-ink, fill: data-fill, inset: 1.5mm)[#text(size: 8pt)[stub → stub → FB]]
  ]

  #segment(48.5, 67, 0, 20)
  #segment(93.5, 67, 0, 20)
  #label(49.5, 70, 18)[#text(size: 8pt)[success]]
  #label(94.5, 70, 18)[#text(size: 8pt)[success]]
  #segment(142, 81, 0, 6)
  #segment(48.5, 87, 93.5, 0)
  #down-arrow(93.5, 87, 4)
  #label(65, 92, 57)[Continue after region]

  #label(0, 103, 164)[#text(size: 8pt)[
    #text(fill: data-ink)[● Data] #h(4mm)
    #text(fill: code-ink)[● Code] #h(4mm)
    Solid arrows: pointers / continuation #h(4mm)
    Dashed arrows: guard failure
  ]]

]
