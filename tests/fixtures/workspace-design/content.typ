// Synthetic contract fixture: plain typography and configurable section order.
#let render(order: ()) = {
  let cv = yaml(sys.inputs.at("cv"))
  let locale = lower(cv.at("locale", default: "en"))
  // This fixture explicitly supports regional variants of these languages.
  let language = locale.split("-").first()
  let ongoing-labels = (en: "Present", fr: "En cours", es: "Actualidad")
  assert(language in ongoing-labels, message: "Unsupported locale: " + locale)
  set page(paper: if sys.inputs.at("paper", default: "letter") == "a4" { "a4" } else { "us-letter" })
  set text(size: 10pt)
  let lines(value) = {
    for (index, line) in value.split("\n").enumerate() {
      if index > 0 { linebreak() }
      text(line)
    }
  }
  let paragraphs(values) = {
    for value in values { par(lines(value)) }
  }
  let bullets(entry) = {
    let values = entry.at("bullets", default: ())
    if values.len() > 0 { list(..values.map(lines)) }
  }
  let dates(entry) = {
    let values = ("start", "end", "year").filter(key => key in entry).map(key => entry.at(key))
    if entry.at("ongoing", default: false) {
      values.push(ongoing-labels.at(language))
    }
    values.join(" / ")
  }
  let entry(item, keys) = {
    for key in keys {
      if key in item { par(lines(item.at(key))) }
    }
    let date = dates(item)
    if date != "" { par(date) }
    bullets(item)
  }
  heading(level: 1, cv.basics.name)
  for key in ("email", "phone", "address", "linkedin", "github", "website") {
    if key in cv.basics { par(cv.basics.at(key)) }
  }
  if "languages" in cv.basics { par(cv.basics.languages.join(", ")) }
  for key in order {
    if key == "professional_profile" and key in cv {
      paragraphs(cv.at(key).split("\n\n"))
    } else if key == "summary" {
      for group in cv.at(key, default: ()) {
        if group.items.len() > 0 {
          heading(level: 2, group.heading)
          par(lines(group.items.join(", ")))
        }
      }
    } else if key == "experience" {
      for item in cv.at(key, default: ()) { entry(item, ("title", "company", "location")) }
    } else if key == "personal_projects" {
      for item in cv.at(key, default: ()) { entry(item, ("name", "description", "url")) }
    } else if key == "education" {
      for item in cv.at(key, default: ()) { entry(item, ("degree", "field", "institution", "location")) }
    } else if key == "sections" {
      for item in cv.at(key, default: ()) {
        if item.at("paragraphs", default: ()).len() > 0 or item.at("bullets", default: ()).len() > 0 {
          heading(level: 2, item.title)
        }
        paragraphs(item.at("paragraphs", default: ()))
        bullets(item)
      }
    }
  }
}
