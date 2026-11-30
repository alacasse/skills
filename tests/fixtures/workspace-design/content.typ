#let render(modern-layout: true) = [
// Shared content traversal: templates change styling, never the selected facts.
#let cv = yaml(sys.inputs.at("cv"))
#let modern = modern-layout
#let locale = cv.at("locale", default: "en")
#let fr = locale == "fr"
#let accent = if modern { rgb("#215C60") } else { rgb("#1A1A1A") }
#let muted = rgb("#52606A")
#let labels = if fr {
  (profile: "Profil professionnel", skills: "Compétences", experience: "Expérience", projects: "Projets", education: "Formation", present: "En cours", start: "Début", end: "Fin", since: "Depuis")
} else {
  (profile: "Professional Profile", skills: "Skills", experience: "Experience", projects: "Projects", education: "Education", present: "Present", start: "Start", end: "End", since: "Since")
}
#set document(title: cv.basics.name + " - CV")
#set page(paper: if sys.inputs.at("paper", default: "letter") == "letter" { "us-letter" } else { "a4" }, margin: if modern { (x: 16mm, top: 13mm, bottom: 14mm) } else { (x: 19mm, top: 11mm, bottom: 11mm) }, footer: context {
  set text(size: 7.5pt, fill: muted)
  grid(columns: (1fr, auto), cv.basics.name, counter(page).display("1 / 1", both: true))
})
#set text(font: ("Carlito", "Liberation Sans", "DejaVu Sans"), size: if modern { 10pt } else { 9.5pt }, lang: locale)
#set par(leading: if modern { 0.55em } else { 0.4em }, spacing: if modern { 0.65em } else { 0.4em })
#set heading(numbering: none)
#show heading: it => it.body
#set list(indent: 9pt, body-indent: 4pt, spacing: if modern { 5.5pt } else { 3pt }, marker: [#text(fill: accent)[•]])
#let section(title) = block(sticky: true, above: if modern { 20pt } else { 10pt }, below: if modern { 6pt } else { 3pt })[
  #heading(level: 1, outlined: false)[#text(size: 11pt, weight: "bold", fill: accent)[#title]]
  #if modern { v(3pt); line(length: 100%, stroke: 0.5pt + accent.lighten(65%)) }
]
#let lines(value) = {
  for (i, line) in value.split("\n").enumerate() {
    if i > 0 { linebreak() }
    text(line)
  }
}
#let paragraphs(value) = {
  for paragraph in value.split("\n\n") { par(lines(paragraph)) }
}
#let bullets(entry) = {
  let items = entry.at("bullets", default: ())
  if items.len() > 0 { list(..items.map(lines)) }
}
#let dates(entry) = {
  let start = entry.at("start", default: "")
  let end = entry.at("end", default: "")
  if entry.at("ongoing", default: false) {
    if start != "" { labels.since + " " + start } else { labels.present }
  } else if start != "" and end != "" {
    start + " – " + end
  } else if start != "" {
    labels.start + (if fr { " : " } else { ": " }) + start
  } else if end != "" {
    labels.end + (if fr { " : " } else { ": " }) + end
  } else { "" }
}
// Two distinct header treatments share the same input and content traversal.
#let entry_heading(title, subtitle: "", date: "") = block(sticky: true, above: if modern { 11pt } else { 6pt }, below: if modern { 5pt } else { 2pt })[
  #heading(level: 2, outlined: false)[
    #grid(columns: (1fr, auto), column-gutter: 10pt,
      [
        #text(size: if modern { 11pt } else { 9.5pt }, weight: "bold", title)
        #if subtitle != "" {
          linebreak()
          text(size: if modern { 9.5pt } else { 8.5pt }, weight: if modern { "bold" } else { "regular" }, fill: accent, subtitle)
        }
      ],
      text(size: 8pt, fill: muted, date),
    )
  ]
]
#let linked(value) = {
  if value.starts-with("https://") or value.starts-with("http://") { link(value, value) } else { text(value) }
}
#text(font: if modern { ("Montserrat", "Liberation Sans", "DejaVu Sans") } else { ("Carlito", "Liberation Sans", "DejaVu Sans") }, size: if modern { 28pt } else { 21pt }, weight: "bold")[#cv.basics.name]
#v(3pt)
#let contacts = ("email", "phone", "address").filter(key => key in cv.basics)
#text(size: 9pt, fill: muted)[
  #for (i, key) in contacts.enumerate() {
    if i > 0 { [ | ] }
    if key == "email" { link("mailto:" + cv.basics.at(key), cv.basics.at(key)) } else { cv.basics.at(key) }
  }
]
#let urls = ("linkedin", "github", "website").filter(key => key in cv.basics)
#if urls.len() > 0 or cv.basics.at("languages", default: ()).len() > 0 {
  linebreak()
  text(size: 9pt, fill: muted)[
    #for (i, key) in urls.enumerate() {
      if i > 0 { [ | ] }
      linked(cv.basics.at(key))
    }
    #if urls.len() > 0 and cv.basics.at("languages", default: ()).len() > 0 { [ | ] }
    #cv.basics.at("languages", default: ()).join(" / ")
  ]
}
#if modern { v(6pt); line(length: 38mm, stroke: 2.5pt + accent) }
#if "professional_profile" in cv { section(labels.profile); paragraphs(cv.professional_profile) }
#if cv.at("summary", default: ()).len() > 0 {
  if cv.summary.any(group => group.items.len() > 0) { section(labels.skills) }
  for group in cv.summary.filter(group => group.items.len() > 0) {
    if lower(group.heading) != lower(labels.skills) { entry_heading(group.heading) }
    lines(group.items.join(", "))
  }
}
#if cv.at("experience", default: ()).len() > 0 {
  section(labels.experience)
  for job in cv.experience {
    if modern {
      entry_heading(job.company, subtitle: job.title + if "location" in job { " · " + job.location } else { "" }, date: dates(job))
    } else {
      entry_heading(job.title + " – " + job.company, subtitle: job.at("location", default: ""), date: dates(job))
    }
    bullets(job)
  }
}
#if cv.at("personal_projects", default: ()).len() > 0 {
  section(labels.projects)
  for project in cv.personal_projects {
    entry_heading(project.name, subtitle: project.at("description", default: ""), date: dates(project))
    if "url" in project { par(linked(project.url)) }
    bullets(project)
  }
}
#if cv.at("education", default: ()).len() > 0 {
  section(labels.education)
  for item in cv.education {
    entry_heading(item.degree + if "field" in item { ", " + item.field } else { "" }, subtitle: item.institution + if "location" in item { " · " + item.location } else { "" }, date: item.at("year", default: ""))
    bullets(item)
  }
}
#for extra in cv.at("sections", default: ()) {
  if extra.at("paragraphs", default: ()).len() > 0 or extra.at("bullets", default: ()).len() > 0 { section(extra.title) }
  for paragraph in extra.at("paragraphs", default: ()) { paragraphs(paragraph) }
  bullets(extra)
}

]
